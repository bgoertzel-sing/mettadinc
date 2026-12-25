#!/usr/bin/env python3
"""runall-speed A4/U2: a cache entry is never used for another binary, compiler, flag set, source or input.
python3 -m unittest tests/dcalc/runall_speed/test_cache.py   (needs gcc; about 10 s)"""
import os, shutil, stat, subprocess, sys, tempfile, unittest
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools')); import dcalc_rescache as RC
CCW = os.path.join(ROOT, 'tools', 'dcalc_cc.py')

def exe(path, text):
    open(path, 'w').write(text); os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR)

def log(root):
    try: return [l.split('\t')[0] for l in open(os.path.join(root, 'log.tsv'))]
    except FileNotFoundError: return []

class ResultCache(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp(prefix='rc-test-', dir=os.path.join(ROOT, 'build') if os.path.isdir(os.path.join(ROOT, 'build')) else None)
        self.cache = os.path.join(self.t, 'cache'); self.old = dict(os.environ); os.environ['DCALC_CACHE'] = self.cache
        for k in [k for k in os.environ if k.startswith('DCALC') and k != 'DCALC_CACHE']: del os.environ[k]
        self.bin = os.path.join(self.t, 'dc'); exe(self.bin, '#!/bin/sh\necho v1; cat "$@"\n')
        self.d = os.path.join(self.t, 'bundle'); os.makedirs(self.d); open(os.path.join(self.d, 'm.metta'), 'w').write('(m 1)\n')
        open(os.path.join(self.d, 'lib.metta'), 'w').write('(lib 1)\n')
    def tearDown(self):
        os.environ.clear(); os.environ.update(self.old); shutil.rmtree(self.t, ignore_errors=True)
    def go(self, args=('m.metta',), **k): return RC.run([self.bin] + list(args), self.d, 60, **k)
    def test_hit_same_binary_and_input(self):
        a = self.go(); b = self.go(); self.assertEqual(a.stdout, b.stdout); self.assertEqual(log(self.cache), ['store', 'hit'])
    def test_other_binary_misses(self):
        self.go(); exe(self.bin, '#!/bin/sh\necho v2; cat "$@"\n')
        self.assertTrue(self.go().stdout.startswith('v2')); self.assertEqual(log(self.cache), ['store', 'store'])
    def test_changed_module_misses(self):
        self.go(); open(os.path.join(self.d, 'm.metta'), 'w').write('(m 2)\n'); self.assertIn('(m 2)', self.go().stdout)
    def test_changed_other_file_in_bundle_misses(self):
        self.go(); open(os.path.join(self.d, 'lib.metta'), 'w').write('(lib 2)\n'); self.go()
        self.assertEqual(log(self.cache), ['store', 'store'])
    def test_other_arguments_miss(self):
        self.go(); self.go(('--beyond-release', 'm.metta')); self.assertEqual(log(self.cache), ['store'])   # cat fails on the flag: rc!=0, not stored
    def test_dcalc_env_and_backend_file_miss(self):
        tool = os.path.join(self.t, 'cadical'); open(tool, 'w').write('a')
        os.environ['DCALC_CADICAL'] = tool; self.go(); open(tool, 'w').write('b'); self.go()
        os.environ['DCALC_CADICAL_SHA256'] = 'x'; self.go(); self.assertEqual(log(self.cache), ['store'] * 3)
    def test_queued_and_unqueued_sections_share(self):
        self.go(); os.environ['DCALC_REAL_CC'] = 'gcc'; self.go(); self.assertEqual(log(self.cache), ['store', 'hit'])
        exe(self.bin, '#!/bin/sh\necho v2; cat "$@"\n'); self.assertTrue(self.go().stdout.startswith('v2'))
    def test_parent_reference_is_not_cached(self):
        open(os.path.join(self.d, 'm.metta'), 'w').write('(Source "../streams/s.tsv")\n'); self.go(); self.go()
        self.assertEqual(log(self.cache), [])
    def test_failure_and_stderr_not_stored(self):
        exe(self.bin, '#!/bin/sh\necho out; echo warn >&2\n'); self.go(); self.go(); self.assertEqual(log(self.cache), [])
    def test_proof_store_not_cached(self):
        os.environ['DCALC_PROOF_STORE'] = self.t; self.go(); self.go(); self.assertEqual(log(self.cache), [])
    def test_slow_hit_keeps_the_limit(self):
        self.go(); ent = [f for f in os.listdir(os.path.join(self.cache, 'run')) if f.endswith('.json')][0]
        p = os.path.join(self.cache, 'run', ent); import json; e = json.load(open(p)); e['wall'] = 100; json.dump(e, open(p, 'w'))
        self.assertRaises(subprocess.TimeoutExpired, self.go)
    def test_tampered_entry_not_used(self):
        self.go(); ent = [f for f in os.listdir(os.path.join(self.cache, 'run')) if f.endswith('.json')][0]
        p = os.path.join(self.cache, 'run', ent); import json; e = json.load(open(p)); e['stdout'] = 'v1\n(m 9)\n'; json.dump(e, open(p, 'w'))
        self.assertIn('(m 1)', self.go().stdout)
    def test_no_cache_dir_no_cache(self):
        del os.environ['DCALC_CACHE']; self.go(); self.assertFalse(os.path.exists(self.cache))
    def test_pure_keys_on_content_not_path(self):
        a = os.path.join(self.t, 'a.txt'); b = os.path.join(self.t, 'b.txt'); open(a, 'w').write('same'); open(b, 'w').write('same')
        RC.run_pure([self.bin, a], 60); r = RC.run_pure([self.bin, b], 60); self.assertEqual(log(self.cache), ['store', 'hit'])
        open(b, 'w').write('other'); self.assertIn('other', RC.run_pure([self.bin, b], 60).stdout)
        exe(self.bin, '#!/bin/sh\necho v3; cat "$@"\n'); self.assertTrue(RC.run_pure([self.bin, a], 60).stdout.startswith('v3'))

@unittest.skipUnless(shutil.which('gcc'), 'gcc not on PATH')
class CompilerCache(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp(prefix='cc-test-'); self.old = dict(os.environ)
        os.environ.update(DCALC_CACHE=os.path.join(self.t, 'cache'), DCALC_REAL_CC='gcc')
        self.h = os.path.join(self.t, 'k.h'); open(self.h, 'w').write('#define K 1\n')
        self.c = os.path.join(self.t, 'x.c'); open(self.c, 'w').write('#include "k.h"\nint f(void) { return K; }\n')
    def tearDown(self):
        os.environ.clear(); os.environ.update(self.old); shutil.rmtree(self.t, ignore_errors=True)
    def cc(self, *flags):
        o = os.path.join(self.t, 'x.o'); r = subprocess.run([sys.executable, CCW, '-O2'] + list(flags) + ['-c', self.c, '-o', o], cwd=self.t)
        self.assertEqual(r.returncode, 0); return open(o, 'rb').read()
    def n(self): return len(os.listdir(os.path.join(self.t, 'cache', 'cc')))
    def test_hit_is_the_same_object(self):
        a = self.cc(); b = self.cc(); self.assertEqual(a, b); self.assertEqual(self.n(), 1)
    def test_changed_header_misses(self):
        a = self.cc(); open(self.h, 'w').write('#define K 2\n'); b = self.cc(); self.assertNotEqual(a, b); self.assertEqual(self.n(), 2)
    def test_changed_source_misses(self):
        self.cc(); open(self.c, 'a').write('int g(void) { return 3; }\n'); self.cc(); self.assertEqual(self.n(), 2)
    def test_changed_flags_miss(self):
        self.cc(); self.cc('-DEXTRA=1'); self.cc('-O0'); self.assertEqual(self.n(), 3)
    def test_other_compiler_misses(self):
        self.cc(); w = os.path.join(self.t, 'gcc2'); exe(w, '#!/bin/sh\nexec gcc "$@"\n'); os.environ['DCALC_REAL_CC'] = w
        try: self.cc()
        except AssertionError: pass
        self.assertNotEqual(self.n(), 1 if os.path.exists(os.path.join(self.t, 'cache', 'cc')) else 0, 'a wrapper compiler is a different compiler')
    def test_tampered_object_not_used(self):
        a = self.cc(); d = os.path.join(self.t, 'cache', 'cc'); e = os.path.join(d, os.listdir(d)[0], 'obj')
        open(e, 'wb').write(b'junk'); self.assertEqual(self.cc(), a)
    def test_compile_error_not_stored(self):
        open(self.c, 'w').write('int f(void) { return }\n'); o = os.path.join(self.t, 'x.o')
        r = subprocess.run([sys.executable, CCW, '-c', self.c, '-o', o], cwd=self.t, capture_output=True)
        self.assertNotEqual(r.returncode, 0); self.assertFalse(os.path.isdir(os.path.join(self.t, 'cache', 'cc')) and os.listdir(os.path.join(self.t, 'cache', 'cc')))

if __name__ == '__main__':
    unittest.main()
