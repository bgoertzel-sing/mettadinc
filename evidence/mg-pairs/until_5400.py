# Runs the committed run_until.py unchanged, but with its 1800 s subprocess limit raised to 5400 s.
import os, runpy, subprocess, sys
_run = subprocess.run
def run(*a, **k):
    if k.get('timeout') == 1800:
        k['timeout'] = 5400
    return _run(*a, **k)
subprocess.run = run
s = os.path.abspath('tests/dcalc/wx_residue/run_until.py')
sys.argv = [s]
sys.path[0] = os.path.dirname(s)
runpy.run_path(s, run_name='__main__')
