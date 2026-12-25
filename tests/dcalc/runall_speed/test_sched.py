#!/usr/bin/env python3
"""runall-speed A3 (scheduler part): a failing queued section fails the run, its output is shown, ordering holds,
and a lane that dies mid-section is a failure, not a pass.   python3 -m unittest tests/dcalc/runall_speed/test_sched.py"""
import os, shutil, signal, subprocess, sys, tempfile, time, unittest
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
S = os.path.join(ROOT, 'tools', 'dcalc_sched.py')

class Sched(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp(prefix='sched-test-'); self.env = dict(os.environ, DCALC_SCHED_DIR=os.path.join(self.t, 'q'))
        self.env.pop('DCALC_CACHE', None); self.env.update(DCALC_KEEP_KB='0', DCALC_HOST_KEEP_KB='0', DCALC_FLOOR_KB='0', DCALC_MEM_KB='%d,%d' % (1 << 40, 1 << 40))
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
    def test_longest_first(self):
        p = os.path.join(self.t, 'peaks.tsv'); open(p, 'w').write('# c\nshort_mutants 1 5\nlong_mutants 1 900\n'); self.env['DCALC_PEAKS'] = p
        for n in ('short', 'unknown', 'long'): self.s(n + '_mutants', 'echo %s >> started; exit 0' % n)
        d = self.s('--drain'); self.assertEqual(d.returncode, 0, d.stdout)
        self.assertEqual(open(os.path.join(self.t, 'started')).read().split(), ['long', 'unknown', 'short'])
        self.assertLess(d.stdout.index('== short_mutants'), d.stdout.index('== long_mutants'))    # printed in list order
    def orphan(self, wait):
        """start a worker from a shell that ends after WAIT s; True if the worker ends by itself"""
        sh = subprocess.run(['sh', '-c', 'DCALC_SCHED_OWNER=$$ "$0" "$1" --worker >/dev/null 2>&1 & echo $!; sleep %s' % wait, sys.executable, S],
                            cwd=self.t, env=self.env, capture_output=True, text=True); pid = int(sh.stdout)
        for _ in range(150):
            try: st = open('/proc/%d/stat' % pid).read().rsplit(')', 1)[1].split()[0]
            except OSError: return True
            if st == 'Z': return True
            time.sleep(0.1)
        os.kill(pid, signal.SIGKILL); return False
    def test_worker_ends_with_its_run(self):
        self.assertTrue(self.orphan('0'))                         # the run is gone before the worker is up
        self.env.update(DCALC_KEEP_KB=str(1 << 41), DCALC_MEM_WAIT='600'); self.s('a_mutants', 'exit 0')
        self.assertTrue(self.orphan('1'))                         # the run ends while the worker waits for memory
    def test_worker_sections_do_not_see_the_owner(self):
        """DCALC_* variables are in the result-cache key: with the worker's own variable in a section's environment, queued and
        unqueued sections never shared a result"""
        w = subprocess.Popen([sys.executable, S, '--worker'], cwd=self.t, env=dict(self.env, DCALC_SCHED_OWNER=str(os.getpid())))
        try:
            self.s('env_mutants', 'echo "${DCALC_SCHED_OWNER-unset}" > owner_seen'); t0 = time.time()
            while not os.path.exists(os.path.join(self.t, 'q', 'env_mutants.rc')) and time.time() - t0 < 20: time.sleep(0.1)
            self.assertEqual(open(os.path.join(self.t, 'owner_seen')).read().strip(), 'unset')      # run by the worker: no drain yet
        finally: w.terminate(); w.wait()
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
        self.env.update(DCALC_KEEP_KB=str(1 << 41), DCALC_MEM_WAIT='1')
        r = self.s('plain', 'touch started'); self.assertEqual(r.returncode, 1); self.assertIn('no memory', r.stdout)
        self.s('a_mutants', 'touch started'); d = self.s('--drain')
        self.assertEqual(d.returncode, 1); self.assertIn('a_mutants: FAIL (no memory', d.stdout)
        self.assertFalse(os.path.exists(os.path.join(self.t, 'started')))      # neither lane started anything, even alone

    def test_running_sections_hold_their_peak(self):
        # 2500 MB available, 1536 MB must stay: one unknown section (700 MB) fits, a second one alongside does not
        self.env.update(DCALC_MEM_KB='%d,%d' % (2500 * 1024, 1 << 40), DCALC_KEEP_KB=str(1536 * 1024), DCALC_MEM_WAIT='2')
        a = subprocess.Popen([sys.executable, S, 'first', 'sleep 6'], cwd=self.t, env=self.env, stdout=subprocess.PIPE, text=True)
        for _ in range(50):
            if os.path.exists(os.path.join(self.t, 'q', 'mem', 'first')): break
            time.sleep(0.1)
        r = self.s('second', 'touch started'); self.assertEqual(r.returncode, 1); self.assertIn('no memory', r.stdout)
        self.assertFalse(os.path.exists(os.path.join(self.t, 'started')))
        self.assertEqual(a.wait(), 0); self.assertFalse(os.path.exists(os.path.join(self.t, 'q', 'mem', 'first')))
        r = self.s('second', 'touch started'); self.assertEqual(r.returncode, 0)          # released after the first ended
    def test_known_peak_and_host_reserve(self):
        self.env.update(DCALC_MEM_KB='%d,%d' % (1 << 40, 3000 * 1024), DCALC_HOST_KEEP_KB=str(2560 * 1024), DCALC_MEM_WAIT='1')
        self.assertEqual(self.s('monitors', 'true').returncode, 0)        # peaks.tsv: small section fits the host reserve
        r = self.s('families', 'touch started'); self.assertEqual(r.returncode, 1)    # 631 MiB peak does not
        self.assertFalse(os.path.exists(os.path.join(self.t, 'started')))
    def test_container_floor(self):
        self.env.update(DCALC_MEM_KB='%d,%d' % (1000 * 1024, 1 << 40), DCALC_FLOOR_KB=str(1024 * 1024), DCALC_MEM_WAIT='1')
        self.assertEqual(self.s('plain', 'true').returncode, 1)
    def test_sections_get_oom_score_adj_500(self):
        self.assertEqual(self.s('plain', 'cat /proc/self/oom_score_adj > adj').returncode, 0)
        self.assertEqual(open(os.path.join(self.t, 'adj')).read().strip(), '500')
    def test_oom_kill_fails_and_reruns(self):
        ev = os.path.join(self.t, 'events'); open(ev, 'w').write('oom_kill 0\n'); self.env['DCALC_MEM_EVENTS'] = ev
        cmd = 'n=$(cat runs 2>/dev/null || echo 0); echo $((n+1)) > runs; echo "oom_kill $((n+1))" > events; exit 1'
        r = self.s('plain', cmd); self.assertEqual(r.returncode, 1); self.assertIn('out-of-memory', r.stdout)
        self.assertEqual(open(os.path.join(self.t, 'runs')).read().strip(), '3')          # first run + 2 reruns, still failed
        os.remove(os.path.join(self.t, 'runs')); open(ev, 'w').write('oom_kill 0\n')
        cmd = 'n=$(cat runs 2>/dev/null || echo 0); echo $((n+1)) > runs; [ $n -ge 1 ] && exit 0; echo "oom_kill 1" > events; exit 1'
        r = self.s('plain', cmd); self.assertEqual(r.returncode, 0); self.assertIn('out-of-memory', r.stdout)   # reported
        r = self.s('plain2', 'exit 3'); self.assertEqual(r.returncode, 3); self.assertNotIn('rerunning', r.stdout)

if __name__ == '__main__':
    unittest.main()
