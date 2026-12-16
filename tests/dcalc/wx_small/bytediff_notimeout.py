"""wx-small review 1: complete byte-diff of the file that metta_bytediff.py's 300 s timeout cuts off
(ex1 belief_memory.metta, --beyond-release), with no timeout. Writes the same body format as
tests/dcalc/m0_like/metta_bytediff.py (EXIT n, --stdout--, stdout, --stderr--, stderr) under the same
file name, so the outputs can be placed in the two metta_bytediff.py run directories and compared with
its `compare`. Prints the request rows (one stdout line per request) whose output line differs.

usage: python3 bytediff_notimeout.py START_DCALC HEAD_DCALC OUTDIR
"""
import os, subprocess, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
REL = 'docs/e0/docs/03_four_worked_examples/validation_bundles/ex1_belief_memory/belief_memory.metta'
MODE = ('beyond', ['--beyond-release'])

def run(dc, out):
    d, f = os.path.split(os.path.join(ROOT, REL))
    t0 = time.time()
    o = subprocess.run([dc] + MODE[1] + [f], cwd=d, capture_output=True)
    body = b'EXIT %d\n--stdout--\n' % o.returncode + o.stdout + b'--stderr--\n' + o.stderr
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, REL.replace('/', '__') + '.' + MODE[0]), 'wb') as fh:
        fh.write(body)
    print('%s rc %d wall %.0f s bytes %d' % (dc, o.returncode, time.time() - t0, len(body)), flush=True)
    return body

if __name__ == '__main__':
    a = run(sys.argv[1], os.path.join(sys.argv[3], 'start'))
    b = run(sys.argv[2], os.path.join(sys.argv[3], 'head'))
    al, bl = a.split(b'\n'), b.split(b'\n')
    print('identical', a == b, 'lines', len(al), len(bl))
    if len(al) == len(bl):
        # line 0 'EXIT n', line 1 '--stdout--', request row k (1-based) on line k+1
        print('changed request rows:', [i - 1 for i, (x, y) in enumerate(zip(al, bl)) if x != y])
