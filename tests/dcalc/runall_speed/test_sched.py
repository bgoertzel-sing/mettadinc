#!/usr/bin/env python3
"""runall-speed A3 (scheduler part): a failing queued section fails the run, its output is shown, ordering holds,
and a lane that dies mid-section is a failure, not a pass.   python3 -m unittest tests/dcalc/runall_speed/test_sched.py"""
import os, shutil, signal, subprocess, sys, tempfile, time, unittest
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
S = os.path.join(ROOT, 'tools', 'dcalc_sched.py')

class Sched(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp(prefix='sched-test-'); self.env = dict(os.environ, DCALC_SCHED_DIR=os.path.join(self.t, 'q'))
        self.env.pop('DCALC_CACHE', None); self.env['DCALC_MIN_MEM_KB'] = '0'
    def tearDown(self): shutil.rmtree(self.t, ignore_errors=True)
    def s(self, *a): return subprocess.run([sys.executable, S] + list(a), cwd=self.t, env=self.env, capture_output=True, text=True)
    def test_unqueued_runs_now_and_returns_its_exit(self):
        self.assertEqual(self.s('plain', 'exit 3').returncode, 3)
    def test_queued_failure_fails_drain(self):
        self.assertEqual(self.s('a_mutants', 'echo A; exit 0').returncode, 0)
        self.assertEqual(self.s('b_mutants', 'echo B-broken; exit 1').returncode, 0)    # queued: the result comes at drain
        d = self.s('--drain'); self.assertEqual(d.returncode, 1); self.assertIn('B-broken', d.stdout)
        self.assertLess(d.stdout.index('== a_mutants'), d.stdout.index('== b_mutants')); self.assertIn('1 failed', d.stdout)
    def test_all_pass(self):
        self.s('a_mutants', 'exit 0'); self.s('e2e_fresh', 'exit 0'); self.assertEqual(self.s('--drain').returncode, 0)
    def test_worker_and_order_constraint(self):
        w = subprocess.Popen([sys.executable, S, '--worker'], cwd=self.t, env=self.env)
        self.s('wx_dproc_gates', 'sleep 3; exit 0')              # list order: the gate section is queued first
        self.s('wx_dproc_mutants', 'cat q/wx_dproc_gates.rc > dep_seen 2>/dev/null; exit 0')   # AFTER: needs its result
        d = self.s('--drain'); w.terminate(); w.wait()
        self.assertEqual(d.returncode, 0, d.stdout); self.assertEqual(open(os.path.join(self.t, 'dep_seen')).read().strip(), '0')
    def test_dead_lane_is_a_failure(self):
        self.s('a_mutants', 'sleep 30')
        w = subprocess.Popen([sys.executable, S, '--worker'], cwd=self.t, env=self.env, start_new_session=True)
        q = os.path.join(self.t, 'q', 'a_mutants.claim')
        for _ in range(50):
            if os.path.exists(q): break
            time.sleep(0.1)
        os.killpg(w.pid, signal.SIGKILL); w.wait()
        d = self.s('--drain'); self.assertEqual(d.returncode, 1); self.assertIn('no result', d.stdout)
    def test_memory_gate_fails_not_skips(self):
        self.env.update(DCALC_MIN_MEM_KB=str(1 << 40), DCALC_MEM_WAIT='1')
        r = self.s('plain', 'touch started'); self.assertEqual(r.returncode, 1); self.assertIn('no memory', r.stdout)
        self.s('a_mutants', 'touch started'); d = self.s('--drain')
        self.assertEqual(d.returncode, 1); self.assertIn('a_mutants: FAIL (no memory', d.stdout)
        self.assertFalse(os.path.exists(os.path.join(self.t, 'started')))      # neither lane started anything, even alone

if __name__ == '__main__':
    unittest.main()
