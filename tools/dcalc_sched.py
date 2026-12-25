#!/usr/bin/env python3
"""runall-speed: runs dcalc-run-all's sections, at most two at a time.
  dcalc_sched.py NAME CMD   run section NAME now (through dcalc_res.py), or, if it is a heavy independent one, queue it
  dcalc_sched.py --worker   second lane, started by dcalc-run-all after the build: runs queued sections
  dcalc_sched.py --drain    end of the run: close the queue, help empty it, print every queued section's output in list
                            order; exit 1 unless every queued section has a result and that result is 0
Queued: every *_mutants section (each builds and runs under its own build/ directory) and the names in HEAVY.  All others run in
the calling lane, in list order, so a section never starts before the unqueued ones listed ahead of it have ended.
AFTER: a queued section that shares files with an earlier queued one waits for its result.
Queued sections get CC=dcalc_cc.py (compiler cache) and WX_MUTANT_JOBS=1.  No section, in either lane, starts unless the
memory rule in wait_mem() lets it (known peaks in peaks.tsv, 1.5 GB container / 2.5 GB host left, 1.0 GB floor); it waits,
and after DCALC_MEM_WAIT seconds (7200) counts as failed, not skipped.  Sections run with oom_score_adj 500; an
out-of-memory kill is a failure and the section is rerun (res())."""
import json, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); Q = os.environ.get('DCALC_SCHED_DIR', 'build/sched')
HEAVY = {'e2e_fresh', 'wx_plainimport_gates', 'wx_until_gates', 'wx_table_symreq_gates', 'wx_weakest_gates', 'wx_sym_replay_neg',
         'wx_dproc_gates', 'wx_sym_gates', 'm6_gates', 'negative_suite'}
# A mutant section runs its gate script on mutant binaries.  These two gate scripts write a fixed build/ path whatever the
# binary (run_dproc_gates.py: build/wx_dproc; run_sym_gates.py: build/sym_gate_proofs), so the gate section and its mutants
# never overlap.  The other gate scripts write under the binary's directory or DCALC_OUT (audit: README.md).
AFTER = {'wx_dproc_mutants': 'wx_dproc_gates', 'wx_sym_mutants': 'wx_sym_gates'}
P = lambda *a: os.path.join(Q, *a)
OWNER = None   # --worker: pid of the run-all it belongs to; the worker ends when that is no longer its parent

def queued(name): return name in HEAVY or name.endswith('_mutants')

MiB = 1024                                                      # in kB
PEAKS = os.environ.get('DCALC_PEAKS') or os.path.join(HERE, '..', 'tests', 'dcalc', 'runall_speed', 'peaks.tsv')
UNKNOWN_KB = 700 * MiB

def env_kb(name, default): return int(os.environ.get(name, default))

def peak_kb(name):
    """known peak of section NAME (peaks.tsv: section, MiB = max RSS in a recorded run), else 700 MB"""
    try:
        for l in open(PEAKS):
            f = l.split()
            if len(f) >= 2 and f[0] == name and f[1].isdigit(): return int(f[1]) * MiB
    except OSError: pass
    return UNKNOWN_KB

def walls():
    """recorded wall seconds per section (peaks.tsv, third column).  Only the start order depends on it, never a result."""
    try: return {f[0]: int(f[2]) for f in map(str.split, open(PEAKS)) if len(f) == 3 and f[0] != '#' and f[2].isdigit()}
    except OSError: return {}

def mem_kb():
    """(container, host) available kB.  Container: memory.max - memory.current + inactive_file + active_file
    (both file caches can be reclaimed); host: MemAvailable.  Without a cgroup limit the container is the host."""
    if os.environ.get('DCALC_MEM_KB'): return tuple(int(x) for x in os.environ['DCALC_MEM_KB'].split(','))   # tests only
    host = next(int(l.split()[1]) for l in open('/proc/meminfo') if l.startswith('MemAvailable'))
    cont = host
    try:
        mx = open('/sys/fs/cgroup/memory.max').read().strip()
        if mx != 'max':
            st = dict(l.split() for l in open('/sys/fs/cgroup/memory.stat'))
            cont = (int(mx) - int(open('/sys/fs/cgroup/memory.current').read())
                    + int(st['inactive_file']) + int(st['active_file'])) // 1024
    except (OSError, ValueError, KeyError): pass
    return cont, host

def avail_kb(): return min(mem_kb())

def reserved_kb():
    """sum of the known peaks of this run's sections that are running now (P('mem')/<section>: lane pid, kB)"""
    d = P('mem'); os.makedirs(d, exist_ok=True); tot = 0
    for n in os.listdir(d):
        try:
            pid, kb = open(os.path.join(d, n)).read().split(); os.kill(int(pid), 0); tot += int(kb)
        except ProcessLookupError:
            try: os.remove(os.path.join(d, n))
            except OSError: pass
        except (OSError, ValueError): pass
    return tot

def wait_mem(name):
    """Start rule (cos answer 1, 2026-12-24): start NAME only if, after subtracting its known peak and the known peaks of
    this run's running sections, DCALC_KEEP_KB (1.5 GB) of the container and DCALC_HOST_KEEP_KB (2.5 GB) of the host
    stay available, and the container has at least DCALC_FLOOR_KB (1.0 GB) now.  Waits; after DCALC_MEM_WAIT s (7200)
    the section counts as failed, not skipped.  Check and reservation happen under one lock, so two lanes never both
    take the same headroom."""
    import fcntl
    need = peak_kb(name); keep_c = env_kb('DCALC_KEEP_KB', 1536 * MiB); keep_h = env_kb('DCALC_HOST_KEEP_KB', 2560 * MiB)
    floor = env_kb('DCALC_FLOOR_KB', 1024 * MiB); t0 = time.time(); told = False; os.makedirs(P('mem'), exist_ok=True)
    while True:
        if OWNER and os.getppid() != OWNER: sys.exit('dcalc_sched worker: its run-all is gone, stopping')
        with open(P('mem.lock'), 'a') as lk:
            fcntl.flock(lk, fcntl.LOCK_EX)
            (c, h), r = mem_kb(), reserved_kb()
            if c >= floor and c - need - r >= keep_c and h - need - r >= keep_h:
                with open(P('mem', name), 'w') as f: f.write('%d %d\n' % (os.getpid(), need))
                return True
        if time.time() - t0 > float(os.environ.get('DCALC_MEM_WAIT', 7200)): return False
        if not told:
            print('waiting for memory: %s needs %d kB; container %d kB, host %d kB available, %d kB held by running sections'
                  % (name, need, c, h, r), flush=True); told = True
        time.sleep(5)

def oom_kills():
    ev = os.environ.get('DCALC_MEM_EVENTS', '/sys/fs/cgroup/memory.events')       # tests point it elsewhere
    try: return int(dict(l.split() for l in open(ev)).get('oom_kill', 0))
    except (OSError, ValueError): return 0

def raise_oom_adj():
    """our sections are the first the kernel stops when memory runs out, never another bot's run"""
    try:
        with open('/proc/self/oom_score_adj', 'w') as f: f.write(os.environ.get('DCALC_OOM_ADJ', '500'))
    except OSError: pass

def res(name, cmd, **k):
    """run section NAME through dcalc_res.py under the start rule.  A section stopped by an out-of-memory kill is a
    failed section, never a skipped one (nonzero exit while the cgroup's oom_kill count rose): it is reported and rerun (up to DCALC_OOM_RERUNS times, 2); a rerun that
    passes is reported next to the OOM line."""
    out = k.get('stdout') or sys.stdout
    for attempt in range(1 + int(os.environ.get('DCALC_OOM_RERUNS', 2))):
        if not wait_mem(name): print('dcalc_sched %s: FAIL (no memory to start it)' % name, file=out, flush=True); return 1
        o0 = oom_kills()
        try: rc = subprocess.call([sys.executable, os.path.join(HERE, 'dcalc_res.py'), name, cmd], preexec_fn=raise_oom_adj, **k)
        finally:
            try: os.remove(P('mem', name))
            except OSError: pass
        if rc == 0 or oom_kills() == o0: return rc
        # the kernel may have stopped a process deep inside the section, so its exit code can be anything nonzero
        print('dcalc_sched %s: FAIL (exit %d with an out-of-memory kill in the container meanwhile); rerunning' % (name, rc),
              file=out, flush=True)
    return rc

def jobs():
    try: return [json.loads(l) for l in open(P('queue')) if l.endswith('\n')]
    except FileNotFoundError: return []

def rc_of(name):
    try: return int(open(P(name + '.rc')).read())
    except (OSError, ValueError): return None

def claim():
    """longest runnable queued section by recorded wall time (one without a record counts as 600 s; ties in list order), or None"""
    js = jobs(); names = [j[0] for j in js]; w = walls()
    for name, cmd in sorted(js, key=lambda j: -w.get(j[0], 600)):
        dep = AFTER.get(name)
        if os.path.exists(P(name + '.claim')) or (dep in names and rc_of(dep) is None and not owner_dead(dep)): continue
        try: fd = os.open(P(name + '.claim'), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError: continue
        os.write(fd, str(os.getpid()).encode()); os.close(fd); return name, cmd

def work(alive=lambda: True):
    env = dict(os.environ, WX_MUTANT_JOBS='1')
    if os.environ.get('DCALC_CACHE'): env.update(DCALC_REAL_CC=os.environ.get('CC') or 'gcc', CC=os.path.join(HERE, 'dcalc_cc.py'))
    while alive():
        closed = os.path.exists(P('closed')); j = claim()
        if not j:
            if closed and all(os.path.exists(P(n + '.claim')) for n, _ in jobs()): return
            time.sleep(1); continue
        with open(P(j[0] + '.out'), 'w') as f: r = res(j[0], j[1], stdout=f, stderr=subprocess.STDOUT, env=env)
        with open(P(j[0] + '.tmp'), 'w') as f: f.write('%d\n' % r)
        os.rename(P(j[0] + '.tmp'), P(j[0] + '.rc'))

def owner_dead(name):
    """True if section NAME was started, has no result, and the lane that started it is gone"""
    if rc_of(name) is not None: return False
    try: pid = int(open(P(name + '.claim')).read())
    except (OSError, ValueError): return False                   # not started yet
    try: os.kill(pid, 0); return False
    except ProcessLookupError: return rc_of(name) is None

def drain():
    open(P('closed'), 'w').close(); work(); bad = 0
    for name, _ in jobs():
        while rc_of(name) is None and os.path.exists(P(name + '.claim')) and not owner_dead(name): time.sleep(1)
        r = rc_of(name); print('== %s (queued section)' % name)
        if os.path.exists(P(name + '.out')): sys.stdout.write(open(P(name + '.out'), errors='replace').read())
        if r is None: print('dcalc_sched %s: FAIL (no result)' % name)
        bad += r != 0; sys.stdout.flush()
    print('dcalc_sched: %d queued sections, %d failed' % (len(jobs()), bad)); return 1 if bad else 0

def main(a):
    os.makedirs(Q, exist_ok=True)
    if a == ['--worker']:
        global OWNER
        OWNER = int(os.environ.pop('DCALC_SCHED_OWNER', None) or os.getppid())   # pop: sections must not inherit it (cache key)
        work(lambda: os.getppid() == OWNER); return 0
    if a == ['--drain']: return drain()
    name, cmd = a
    if not queued(name): return res(name, cmd)
    with open(P('queue'), 'a') as f: f.write(json.dumps([name, cmd]) + '\n')
    print('queued: result below, after the unqueued sections'); return 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
