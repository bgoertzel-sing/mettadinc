#!/usr/bin/env python3
"""Do 1 (runall-speed): per-section wall and CPU time from dcalc-run-all logs.
Usage: section_table.py NAME=LOG [NAME=LOG ...]
Reads the 'resource STEP: exit E, wall W s, user U s, sys S s, max RSS K KiB' lines that
tools/dcalc_res.py prints, and prints a Markdown table sorted by the first log's wall time,
longest first, with one wall/CPU column pair per log."""
import re, sys
PAT = re.compile(r'^resource (\S+): exit (-?\d+), wall ([\d.]+) s, user ([\d.]+) s, sys ([\d.]+) s, max RSS (\d+) KiB')
runs = []
for arg in sys.argv[1:]:
    name, path = arg.split('=', 1)
    rows = {}
    for line in open(path, errors='replace'):
        m = PAT.match(line)
        if m:
            st, e, w, u, s, k = m.groups()
            rows[st] = (int(e), float(w), float(u) + float(s), int(k))
    runs.append((name, rows))
first = runs[0][1]
names = sorted(first, key=lambda s: -first[s][1])
for n, rows in runs[1:]:
    names += [s for s in rows if s not in names]
hdr = '| # | section | ' + ' | '.join('%s wall s | %s CPU s | %s exit' % (n, n, n) for n, _ in runs) + ' | max RSS MiB |'
print(hdr); print('|' + '---|' * (hdr.count('|') - 1))
for i, s in enumerate(names, 1):
    cells = []
    rss = 0
    for n, rows in runs:
        if s in rows:
            e, w, c, k = rows[s]; cells.append('%.0f | %.0f | %d' % (w, c, e)); rss = max(rss, k)
        else:
            cells.append('- | - | -')
    print('| %d | %s | %s | %.0f |' % (i, s, ' | '.join(cells), rss / 1024))
for n, rows in runs:
    print('\n%s: %d sections, wall sum %.0f s (%.2f h), CPU sum %.0f s, peak child RSS %.0f MiB' % (
        n, len(rows), sum(r[1] for r in rows.values()), sum(r[1] for r in rows.values()) / 3600,
        sum(r[2] for r in rows.values()), max(r[3] for r in rows.values()) / 1024))
