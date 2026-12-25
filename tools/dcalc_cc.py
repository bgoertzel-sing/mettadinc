#!/usr/bin/env python3
"""runall-speed: content-addressed compiler cache for dcalc objects (used as CC by dcalc-run-all).
Usage: dcalc_cc.py ARGS...   with DCALC_REAL_CC = the compiler and DCALC_CACHE = the cache directory.
Only `-c ONE.c -o OBJ` compiles are cached; everything else (links, -g builds, several sources) goes straight
to the compiler.  Key = sha256 of: compiler identity (resolved file's sha256, `-v` text, cc1 path/size/mtime),
the arguments without the -o value, and the full preprocessed text of the source.  So a mutant's changed file, or any
file that sees a changed header, macro or flag, is compiled; an unchanged one is copied.  An entry holds the object,
the compiler's stderr and the object's sha256, which is checked on every hit.  Failed compiles are never stored."""
import hashlib, json, os, shutil, subprocess, sys, tempfile

def sha(b): return hashlib.sha256(b).hexdigest()

def identity(cc):
    p = shutil.which(cc)
    if not p: return None
    v = subprocess.run([cc, '-v'], capture_output=True)
    c1 = subprocess.run([cc, '-print-prog-name=cc1'], capture_output=True, text=True).stdout.strip()
    if v.returncode != 0 or not os.path.isfile(c1): return None      # not a gcc we can identify: do not cache
    st = os.stat(c1)
    return [os.path.realpath(p), sha(open(p, 'rb').read()), sha(v.stdout + v.stderr), c1, st.st_size, st.st_mtime_ns]

def parse(args):
    """(output, arguments without -o OUT) for a cacheable compile, else None"""
    if args.count('-c') != 1 or args.count('-o') != 1: return None
    i = args.index('-o')
    if i + 1 >= len(args): return None
    rest = args[:i] + args[i + 2:]
    if sum(a.endswith('.c') and not a.startswith('-') for a in rest) != 1: return None
    if any(a.startswith(('-g', '-M', '-save-temps', '--coverage', '-fprofile', '@')) for a in rest): return None
    return args[i + 1], rest

def main():
    args = sys.argv[1:]; cc = os.environ.get('DCALC_REAL_CC') or 'gcc'; root = os.environ.get('DCALC_CACHE')
    real = lambda: os.execvp(cc, [cc] + args)
    c = parse(args) if root else None
    if not c: real()
    out, rest = c
    ident = identity(cc)
    if not ident: real()
    pre = subprocess.run([cc] + ['-E' if a == '-c' else a for a in rest], capture_output=True)
    if pre.returncode != 0: real()                                    # let the compiler report it
    key = sha(json.dumps([ident, rest, sha(pre.stdout)]).encode())
    d = os.path.join(root, 'cc'); ent = os.path.join(d, key)
    try:
        meta = json.load(open(os.path.join(ent, 'meta.json'))); obj = open(os.path.join(ent, 'obj'), 'rb').read()
        if meta['key'] == key and sha(obj) == meta['sha256']:
            with open(out, 'wb') as f: f.write(obj)
            sys.stderr.write(meta['stderr']); return 0
    except (OSError, ValueError, KeyError): pass
    p = subprocess.run([cc] + args, stderr=subprocess.PIPE, text=True, errors='replace')
    sys.stderr.write(p.stderr)
    if p.returncode != 0: return p.returncode
    os.makedirs(d, exist_ok=True); tmp = tempfile.mkdtemp(dir=d)
    obj = open(out, 'rb').read()
    with open(os.path.join(tmp, 'obj'), 'wb') as f: f.write(obj)
    with open(os.path.join(tmp, 'meta.json'), 'w') as f: json.dump({'key': key, 'sha256': sha(obj), 'stderr': p.stderr}, f)
    try: os.rename(tmp, ent)                                          # atomic; a parallel job may have stored it first
    except OSError: shutil.rmtree(tmp, ignore_errors=True)
    return 0

if __name__ == '__main__':
    sys.exit(main())
