#!/usr/bin/env python3
"""t-2026-12-20-mettadinc-wx-ex3-graded step 5 (copied from wx_fornonsym/bytediff.py, itself from wx_residue/bytediff.py, unchanged logic): byte-diff of every tracked .metta, both modes, start binary
usage: bytediff.py BEFORE_DCALC AFTER_DCALC OUT_TSV
Each tracked *.metta is run alone (cwd = its directory), --beyond-release and release, by both binaries; stdout is
compared byte for byte.  OUT_TSV lists every file and mode whose output differs, with the number of changed lines
and, per changed line, the request and the status before -> after.  The last line is a summary.
Slow: about 1450 engine calls in sequence; 15 minutes or more on a loaded host."""
import os, re, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
B, A, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
files = subprocess.run(['git', '-c', 'submodule.recurse=false', 'ls-files', '*.metta'], cwd=ROOT, capture_output=True, text=True).stdout.split()
def run(dc, f, beyond):
    try:
        p = subprocess.run([dc] + (['--beyond-release'] if beyond else []) + [os.path.basename(f)], cwd=os.path.join(ROOT, os.path.dirname(f)),
                           capture_output=True, timeout=3600)
        return p.stdout + b'\n#rc=%d' % p.returncode
    except subprocess.TimeoutExpired: return b'#timeout'
def st(l): m = re.search(r'=> \(Result \(Status (\w+)\)', l); return m.group(1) if m else '-'
rows, same, diff, tmo = [], 0, 0, 0
for f in files:
    for beyond in (True, False):
        b, a = run(B, f, beyond), run(A, f, beyond)
        if b'#timeout' in (b, a):   # never count two timeouts as identical
            tmo += 1; rows.append('\t'.join([f, 'beyond' if beyond else 'release', '-', 'timeout after 3600 s', 'timeout' if b == b'#timeout' else 'ran', 'timeout' if a == b'#timeout' else 'ran'])); continue
        if b == a: same += 1; continue
        diff += 1
        bl, al = b.decode(errors='replace').split('\n'), a.decode(errors='replace').split('\n')
        ch = [(i + 1, x, y) for i, (x, y) in enumerate(zip(bl, al)) if x != y]
        if len(bl) != len(al): ch.append((min(len(bl), len(al)) + 1, 'lines %d' % len(bl), 'lines %d' % len(al)))
        for i, x, y in ch:
            rows.append('\t'.join([f, 'beyond' if beyond else 'release', str(i), y.split(' => ')[0][:160], st(x), st(y)]))
with open(OUT, 'w') as fh:
    fh.write('# byte-diff of %d tracked .metta files x 2 modes: before %s, after %s\n' % (len(files), B, A))
    fh.write('file\tmode\tline\trequest\tstatus_before\tstatus_after\n')
    for r in rows: fh.write(r + '\n')
    fh.write('# summary: %d file-modes identical, %d differ, %d timed out (%d rows)\n' % (same, diff, tmo, len(rows)))
print('bytediff: %d identical, %d differ, %d timed out, %d rows' % (same, diff, tmo, len(rows)))
