#!/usr/bin/env python3
"""runall-speed: runs dcalc-run-all's sections, at most two at a time.
  dcalc_sched.py NAME CMD   run section NAME now (through dcalc_res.py), or, if it is a heavy independent one, queue it
  dcalc_sched.py --worker   second lane, started by dcalc-run-all after the build: runs queued sections
  dcalc_sched.py --drain    end of the run: close the queue, help empty it, print every queued section's output in list
                            order; exit 1 unless every queued section has a result and that result is 0
Queued: every *_mutants section (each builds and runs under its own build/ directory) and the names in HEAVY.  All others run in
the calling lane, in list order, so a section never starts before the unqueued ones listed ahead of it have ended.
AFTER: a queued section that shares files with an earlier queued one waits for its result.
Queued sections get CC=dcalc_cc.py (compiler cache) and WX_MUTANT_JOBS=1.  No section, in either lane, starts while less
than DCALC_MIN_MEM_KB (3 GB) is available (the smaller of MemAvailable and the cgroup's memory.max - memory.current
+ inactive_file).  It waits; after DCALC_MEM_WAIT seconds (7200) it counts as failed, not skipped."""
import json, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); Q = os.environ.get('DCALC_SCHED_DIR', 'build/sched')
HEAVY = {'e2e_fresh', 'wx_plainimport_gates', 'wx_until_gates', 'wx_table_symreq_gates', 'wx_weakest_gates', 'wx_sym_replay_neg',
         'wx_dproc_gates', 'wx_sym_gates'}
# A mutant section runs its gate script on mutant binaries.  These two gate scripts write a fixed build/ path whatever the
# binary (run_dproc_gates.py: build/wx_dproc; run_sym_gates.py: build/sym_gate_proofs), so the gate section and its mutants
# never overlap.  The other gate scripts write under the binary's directory or DCALC_OUT (audit: README.md).
AFTER = {'wx_dproc_mutants': 'wx_dproc_gates', 'wx_sym_mutants': 'wx_sym_gates'}
P = lambda *a: os.path.join(Q, *a)

def queued(name): return name in HEAVY or name.endswith('_mutants')

def avail_kb():
    have = next(int(l.split()[1]) for l in open('/proc/meminfo') if l.startswith('MemAvailable'))
    try:
        mx = open('/sys/fs/cgroup/memory.max').read().strip()
        if mx != 'max':
            cur = int(open('/sys/fs/cgroup/memory.current').read())
            ina = next(int(l.split()[1]) for l in open('/sys/fs/cgroup/memory.stat') if l.startswith('inactive_file '))
            have = min(have, (int(mx) - cur + ina) // 1024)
    except (OSError, ValueError, StopIteration): pass
    return have

def wait_mem():
    need = int(os.environ.get('DCALC_MIN_MEM_KB', 3 * 1024 * 1024)); t0 = time.time(); told = False
    while True:
        have = avail_kb()
        if have >= need: return True
        if time.time() - t0 > float(os.environ.get('DCALC_MEM_WAIT', 7200)): return False
        if not told: print('waiting for memory: %d kB available, %d needed' % (have, need), flush=True); told = True
        time.sleep(5)

def res(name, cmd, **k):
    if not wait_mem(): print('dcalc_sched %s: FAIL (no memory to start it)' % name, file=k.get('stdout') or sys.stdout, flush=True); return 1
    return subprocess.call([sys.executable, os.path.join(HERE, 'dcalc_res.py'), name, cmd], **k)

def jobs():
    try: return [json.loads(l) for l in open(P('queue')) if l.endswith('\n')]
    except FileNotFoundError: return []

def rc_of(name):
    try: return int(open(P(name + '.rc')).read())
    except (OSError, ValueError): return None

def claim():
    """next runnable queued section, or None"""
    names = [j[0] for j in jobs()]
    for name, cmd in jobs():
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
        pp = os.getppid(); work(lambda: os.getppid() == pp); return 0
    if a == ['--drain']: return drain()
    name, cmd = a
    if not queued(name): return res(name, cmd)
    with open(P('queue'), 'a') as f: f.write(json.dumps([name, cmd]) + '\n')
    print('queued: result below, after the unqueued sections'); return 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
