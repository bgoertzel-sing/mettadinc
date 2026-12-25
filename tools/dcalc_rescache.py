"""runall-speed: content-addressed cache of deterministic test processes (dcalc runs and Python replays).
run(cmd, cwd, timeout, inputs=()) behaves like subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout).
Active only when DCALC_CACHE names a directory (dcalc-run-all makes a fresh one per run); otherwise it just runs cmd.
Key = sha256 of: the argument list; the sha256 of every argument that is a file (so the binary, the script and the
modules); the sha256 of every file under cwd and under `inputs` (files or directories); every DCALC_* variable except
DCALC_CACHE and DCALC_PROOF_DIR (scratch places) and DCALC_REAL_CC (read only by dcalc_cc.py; the scheduler's worker
sets it, so with it in the key queued and unqueued sections never shared a result); and the
sha256 of the files those variables name (the proof backend).  Not stored (always run): a tree with an input that
points outside it ("../"), DCALC_PROOF_STORE / DCALC_PROOF_KEEP set (the run has side effects), a non-zero
exit, any stderr, a timeout.  Entries carry their key and a sha256 of exit code and stdout, checked on every hit.
run_pure(cmd, timeout) is for a script whose answer is a function of the CONTENT of its file arguments only (replay_m6.py:
reads two files, prints verdicts, never their names).  Its key holds the content of each file argument and not its
path, so a mutant whose output equals the control's gets the control's replay; exit 1 (rejected) is stored too.
A hit whose original run took longer than this caller's timeout raises TimeoutExpired, as the run itself would."""
import fcntl, hashlib, json, os, subprocess, sys, tempfile, time

def _sha(b): return hashlib.sha256(b).hexdigest()
def _fsha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

def _tree(d):
    """[(relative path, sha256)] of every file under d, or None if some .metta file names a path outside it"""
    out = []
    for base, dirs, files in os.walk(d):
        dirs.sort()
        for n in sorted(files):
            p = os.path.join(base, n)
            if n.endswith('.metta'):
                with open(p, 'rb') as f:
                    if b'"../' in f.read(): return None
            out.append((os.path.relpath(p, d), _fsha(p)))
    return out

def key_pure(cmd):
    env = {k: v for k, v in os.environ.items() if k.startswith('DCALC') and k not in ('DCALC', 'DCALC_OUT', 'DCALC_CACHE', 'DCALC_PROOF_DIR')}
    return _sha(json.dumps([['pure', sys.version], ['env', sorted(env.items())],
                            [['file', _fsha(c)] if os.path.isfile(c) else ['arg', c] for c in map(str, cmd)]]).encode())

def key(cmd, cwd, inputs=()):
    """cache key, or None when the run must not be cached"""
    env = {k: v for k, v in os.environ.items() if k.startswith('DCALC') and k not in ('DCALC_CACHE', 'DCALC_PROOF_DIR', 'DCALC_REAL_CC')}
    if env.get('DCALC_PROOF_STORE') or env.get('DCALC_PROOF_KEEP'): return None
    ident = [['cmd', [str(c) for c in cmd]], ['python', sys.version], ['env', sorted(env.items())]]
    for c in list(cmd) + sorted(env.values()):
        p = os.path.join(cwd, str(c))
        if os.path.isfile(p): ident.append(['file', str(c), _fsha(p)])
    for d in [cwd] + list(inputs):
        if os.path.isdir(d):
            t = _tree(d)
            if t is None: return None
            ident.append(['tree', t])
        else: ident.append(['file', d, _fsha(d)])
    return _sha(json.dumps(ident).encode())

def _load(ent, k):
    try:
        with open(ent) as f: e = json.load(f)
        return e if e['key'] == k and _sha(json.dumps([e['rc'], e['stdout']]).encode()) == e['sha256'] else None
    except (OSError, ValueError, KeyError, AttributeError): return None

def run(cmd, cwd, timeout, inputs=()):
    cwd = os.path.abspath(cwd)
    return _cached(cmd, cwd, timeout, lambda: key(cmd, cwd, inputs), (0,))
def run_pure(cmd, timeout): return _cached(cmd, None, timeout, lambda: key_pure(cmd), (0, 1))

def _cached(cmd, cwd, timeout, mkkey, store):
    root = os.environ.get('DCALC_CACHE')
    go = lambda: subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    k = mkkey() if root else None
    if not k: return go()
    d = os.path.join(root, 'run'); os.makedirs(d, exist_ok=True); ent = os.path.join(d, k + '.json')
    with open(os.path.join(d, k + '.lock'), 'w') as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)                 # a parallel section asking for the same run waits for it
        e = _load(ent, k)
        if e:
            _log(root, 'hit', k, cmd, e['wall'])
            if e['wall'] > timeout: raise subprocess.TimeoutExpired(cmd, timeout)
            return subprocess.CompletedProcess(cmd, e['rc'], e['stdout'], '')
        t0 = time.time(); p = go(); wall = time.time() - t0
        if p.returncode in store and not p.stderr and mkkey() == k:     # inputs unchanged during the run
            fd, tmp = tempfile.mkstemp(dir=d)
            with os.fdopen(fd, 'w') as f: json.dump({'key': k, 'rc': p.returncode, 'sha256': _sha(json.dumps([p.returncode, p.stdout]).encode()), 'stdout': p.stdout, 'wall': wall, 'cmd': [str(c) for c in cmd]}, f)
            os.rename(tmp, ent); _log(root, 'store', k, cmd, wall)
        return p

def _log(root, what, k, cmd, wall):
    with open(os.path.join(root, 'log.tsv'), 'a') as f: f.write('%s\t%s\t%.1f\t%s\n' % (what, k[:16], wall, ' '.join(str(c) for c in cmd)))
