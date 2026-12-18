#!/usr/bin/env python3
"""t-2026-12-18-mettadinc-wx-table-symreq (worked examples step 10, T-TABLE-SYMREQ) gates for CheckBlockPartition on
the table engine (src/dcalc/ops_bpart.c, beyond release only; ops_dispatch.c routes it after the symbolic opt-in).
  tab:     fixtures/tp_tab.metta -- a module the table engine admits whole; one partition per obligation with the
           hand answer (Good Checked; Gap Coverage d; Overlap Disjointness c; Mixed Constancy c; Unstable Stability a;
           BadRep Membership c; AnyUp Checked), and (Budget ..) Unsupported.  Release: all Unsupported, start reason.
  reach:   fixtures/tp_reach.metta -- untabulated machines (If in Body maps) on a Reach carrier read as its exact
           reachable set: Checked 4 states / Constancy at 4 / Stability at 2; a 65536-state reach set and a refused
           Product carrier Unsupported with the reason (never truncated).  Release: NatArith outside the first release.
  mg:      doc04 mg rows 10 11 78-82 (C-REQ-SYM-GATE): beyond = the doc's answers; release = the start commit's reasons
           (step1_first_refusal.tsv), so the path never fires in release.
  nosym:   ops_bpart.c names nothing of the symbolic engine (no dc_req_sym, sym_*, dc_bdd_*, ops_sym), and its object
           file has no undefined symbol of it.
  xcheck:  every tracked .metta with a CheckBlockPartition request, run beyond release as written and with its modules
           switched (Carriers Symbolic -> Carriers Enumerated, with Use Families for Successor Any; Profile Crisp -> the
           long form with Carriers Symbolic), every Derive of a CheckBlockPartition also run as a request;
           wherever the table engine and the symbolic engine both answer the same request (table Checked/Refuted;
           symbolic Checked/Refuted, or Conditional "decision-diagram answer" without a proof backend, read as holds),
           they must agree: both hold, or both refute with the same obligation and witness (words by value).
           fixtures/tp_dual.metta is written in the fragment both engines read, with hand answers.  The count of such rows is printed and must be > 0.
DCALC_TSR_DC overrides the build dir (run_table_symreq_mutants.py), DCALC_TSR_ROOT the tree read by 'nosym'."""
import os, re, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
BD = os.environ.get('DCALC_TSR_DC') or os.path.join(ROOT, 'build', 'dcalc')
DC = os.path.join(BD, 'dcalc')
AROOT = os.environ.get('DCALC_TSR_ROOT') or ROOT
FX = os.path.join(HERE, 'fixtures')
MG = os.path.join(ROOT, 'docs', 'e0', 'docs', '04_omega_memory_goals_part1', 'validation_bundle')
M0 = 'request CheckBlockPartition is outside the M0 fragment'
NAT = 'library NatArith is outside the first release'
fails = 0
def report(name, ok, det=''):
    global fails
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', name, '' if ok else '  :: %s' % (det,)))
    if not ok: fails += 1
def status(l): m = re.search(r'=> \(Result \(Status (\w+)\)', l); return m.group(1) if m else 'MISSING'
def reason(l): m = re.search(r'\(Reason "((?:[^"\\]|\\.)*)"\)', l); return m.group(1) if m else ''
def obl(l): m = re.search(r'\(Value \(Refuted \(Obligation (\w+)\) \(Witness (.*?)\)\)\) \(Evidence', l); return (m.group(1), m.group(2)) if m else None
def run(args, cwd, timeout=900):
    p = subprocess.run([DC] + args, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    return p.returncode, [l for l in p.stdout.splitlines() if ' => (Result ' in l]
def table_ans(l): return '(Kind TablePartition)' in l or '(Evidence (Witness (State ' in l
def sym_ans(l): return '(Fragment M3-SymbolicBitVector)' in l
# tab
TAB = [('Good', 'Checked', None), ('Gap', 'Refuted', ('Coverage', 'd')), ('Overlap', 'Refuted', ('Disjointness', 'c')),
       ('Mixed', 'Refuted', ('Constancy', 'c')), ('Unstable', 'Refuted', ('Stability', 'a')), ('BadRep', 'Refuted', ('Membership', 'c')),
       ('AnyUp', 'Checked', None), ('Good+Budget', 'Unsupported', None)]
REACH = [('Whole/Step2QLive', 'Checked', None, '(States 4)'), ('Whole/Step2Live', 'Refuted', ('Constancy', '4'), ''),
         ('Halves/Step2Live', 'Refuted', ('Stability', '2'), ''),
         ('OdoAll/OdoW', 'Unsupported', None, 'carrier OdoLive: the reachable set exceeds 4096 states'),
         ('QAll/Odo', 'Unsupported', None, 'carrier Q is not enumerated by the table engine')]
for mode in ('--beyond-release', 'release'):
    a = [mode] if mode != 'release' else []
    rc, lines = run(a + ['tp_tab.metta'], FX)
    report('tab (%s): dcalc exit 0, %d requests' % (mode, len(TAB)), rc == 0 and len(lines) == len(TAB), (rc, len(lines)))
    for (nm, st, ob), l in zip(TAB, lines):
        if mode == 'release': report('Tab (release): %s Unsupported: %s' % (nm, M0), status(l) == 'Unsupported' and reason(l) == M0, (status(l), reason(l)[:160])); continue
        ok = status(l) == st and (ob is None or obl(l) == ob) and (st == 'Unsupported' or table_ans(l))
        if st == 'Checked': ok = ok and '(Replayed True)' in l
        if st == 'Refuted': ok = ok and '(Replayed True)' in l
        report('Tab (beyond): %s %s%s' % (nm, st, ' %s at %s' % ob if ob else ''), ok, (status(l), obl(l), reason(l)[:160]))
    rc, lines = run(a + ['tp_reach.metta'], FX)
    report('reach (%s): dcalc exit 0, %d requests' % (mode, len(REACH)), rc == 0 and len(lines) == len(REACH), (rc, len(lines)))
    for (nm, st, ob, frag), l in zip(REACH, lines):
        if mode == 'release': report('Reach (release): %s Unsupported: %s' % (nm, NAT), status(l) == 'Unsupported' and reason(l) == NAT, (status(l), reason(l)[:160])); continue
        ok = status(l) == st and (ob is None or obl(l) == ob) and frag in l and (st == 'Unsupported' or ('(Replayed True)' in l and table_ans(l)))
        report('Reach (beyond): %s %s%s%s' % (nm, st, ' %s at %s' % ob if ob else '', ' [%s]' % frag if frag else ''), ok, (status(l), obl(l), reason(l)[:200]))
# mg
want = {}
for t in open(os.path.join(HERE, 'step1_first_refusal.tsv')):
    if t.startswith('#') or t.startswith('row\t'): continue
    f = t.rstrip('\n').split('\t'); want[int(f[0])] = (f[3], f[8])
for mode in ('--beyond-release', 'release'):
    rc, lines = run(([mode] if mode != 'release' else []) + ['memory_goals.metta'], MG)
    report('mg (%s): dcalc exit 0, 92 rows' % mode, rc == 0 and len(lines) == 92, (rc, len(lines)))
    for r, (doc, rel) in sorted(want.items()):
        l = lines[r - 1] if r <= len(lines) else ''
        if mode == 'release': report('Mg (release): row %d keeps the start reason "%s"' % (r, rel), status(l) == 'Unsupported' and reason(l) == rel, (status(l), reason(l)[:160]))
        else: report('Mg (beyond): row %d %s (doc answer), on the table engine, replayed' % (r, doc), status(l) == doc and table_ans(l) and '(Replayed True)' in l, (status(l), reason(l)[:160]))
# dual: the cross-check fixture's hand answers on the table engine (enumerated copy, as xcheck makes it)
DUAL = ['holds', ('Refuted', 'Constancy', '4'), 'holds', ('Refuted', 'Stability', '0'), ('Refuted', 'Coverage', '4'),
        ('Refuted', 'Disjointness', '2'), ('Refuted', 'Membership', '4')]
# nosym
src = open(os.path.join(AROOT, 'src', 'dcalc', 'ops_bpart.c')).read()
code = re.sub(r'/\*.*?\*/', '', src, flags=re.S)
hits = sorted(set(re.findall(r'\b(dc_req_sym|sym_\w+|dc_bdd_\w+|Sym\w+|ops_sym)\b', code)))
report('Nosym: ops_bpart.c (code, comments stripped) names nothing of the symbolic engine', not hits, hits)
obj = os.path.join(BD, 'ops_bpart.o'); nm = shutil.which('nm') or shutil.which('gcc-nm')
if nm and os.path.exists(obj):
    u = subprocess.run([nm, '-u', obj], capture_output=True, text=True).stdout.split()
    bad = [s for s in u if re.match(r'(dc_req_sym|sym_|dc_bdd_)', s)]
    report('Nosym: ops_bpart.o has no undefined symbol of the symbolic engine (%d undefined)' % len(u), not bad and len(u) > 0, bad)
else: report('Nosym: nm and ops_bpart.o present', False, (nm, obj))
# xcheck
def top_forms(txt):
    """(start, end) of every top-level parenthesised form (comments ';' to end of line and strings skipped)."""
    out, depth, i, st, n = [], 0, 0, -1, len(txt)
    while i < n:
        c = txt[i]
        if c == ';': i = txt.find('\n', i); i = n if i < 0 else i; continue
        if c == '"':
            i += 1
            while i < n and txt[i] != '"': i += 2 if txt[i] == '\\' else 1
        elif c == '(':
            if depth == 0: st = i
            depth += 1
        elif c == ')':
            depth -= 1
            if depth == 0: out.append((st, i + 1))
        i += 1
    return out
def partition_requests(txt):
    """'!(dc.run Module (CheckBlockPartition ..))' for every Derive of a CheckBlockPartition inside a DC.Module."""
    reqs = []
    for a, b in top_forms(txt):
        f = txt[a:b]; m = re.match(r'\(DC\.Module\s+(\S+)', f)
        if not m: continue
        for d in re.finditer(r'\(Derive\s+\S+\s+(\(CheckBlockPartition\s+\S+\s+\(Of\s+\S+?\)\s*(?:\(Budget\s+\(Unrollings\s+\d+\)\)\s*)?\))', f):
            reqs.append('!(dc.run %s %s)' % (m.group(1), d.group(1)))
    return reqs
def word(w):   # a witness as a number: a table word #b<digits>, a symbolic word in decimal; anything else as printed
    return str(int(w[2:], 2)) if re.match(r'^#b[01]+$', w) else w
def verdict(l):
    """holds, or (Refuted, obligation, witness): a symbolic Conditional 'decision-diagram answer' (no proof backend)
    is the symbolic engine's holds; a refutation is compared by obligation and witness (words by value)."""
    o = obl(l)
    return ('Refuted', o[0], word(o[1])) if status(l) == 'Refuted' and o else 'holds' if status(l) in ('Checked', 'Conditional') else status(l)
def keyed(lines):
    out = {}
    for l in lines:
        k = l.split(' => ', 1)[0]
        if '(Claim (CheckBlockPartition ' in l or '(CheckBlockPartition ' in k: out.setdefault(k, l)
    return out
def to_table(txt):
    """Every (Carriers Symbolic) module enumerated instead; Successor Any is then the Families constant, so the module
    uses Families (added to its Use, or a (Use Families) after its Profile)."""
    out, last = [], 0
    for a, b in top_forms(txt):
        f = txt[a:b]
        if f.startswith('(DC.Module') and '(Carriers Symbolic)' in f:
            f = f.replace('(Carriers Symbolic)', '(Carriers Enumerated)')
            u = re.search(r'\(Use ([^()]*)\)', f)
            if u and 'Families' not in u.group(1).split(): f = f[:u.start()] + '(Use %s Families)' % u.group(1) + f[u.end():]
            elif not u:
                pe = f.index('(Profile'); depth = 0
                for j in range(pe, len(f)):
                    depth += f[j] == '('; depth -= f[j] == ')'
                    if depth == 0: break
                f = f[:j + 1] + '\n  (Use Families)' + f[j + 1:]
        out.append(txt[last:a]); out.append(f); last = b
    out.append(txt[last:]); return ''.join(out)
if os.environ.get('DCALC_TSR_SKIP_XCHECK') != '1':
    files = subprocess.run(['git', '-c', 'submodule.recurse=false', 'grep', '-l', 'CheckBlockPartition', '--', '*.metta'], cwd=ROOT, capture_output=True, text=True).stdout.split()
    for g in sorted(os.listdir(FX)):   # this step's fixtures, also before they are committed
        rel = os.path.relpath(os.path.join(FX, g), ROOT)
        if g.endswith('.metta') and rel not in files: files.append(rel)
    XD = os.path.join(BD, 'table_symreq_xcheck'); shutil.rmtree(XD, ignore_errors=True)
    LONG = '(Profile (Dynamics Deterministic) (Values Crisp) (Carriers Symbolic))'
    both = agree = 0; dis = []; perfile = []; rows_seen = 0
    for i, f in enumerate(files):
        src_f = os.path.join(ROOT, f); d = os.path.join(XD, str(i)); os.makedirs(d)
        for g in os.listdir(os.path.dirname(src_f)):
            p = os.path.join(os.path.dirname(src_f), g)
            if os.path.isfile(p): shutil.copy(p, d)
        txt = open(src_f).read(); base = os.path.basename(f); outs = []
        extra = '\n' + '\n'.join(partition_requests(txt)) + '\n'
        for tag, t in (('orig', txt), ('tab', to_table(txt)), ('sym', txt.replace('(Profile Crisp)', LONG))):
            open(os.path.join(d, base), 'w').write(t + extra)
            try: rc, lines = run(['--beyond-release', base], d, timeout=600)
            except subprocess.TimeoutExpired: lines = []
            with open(os.path.join(d, tag + '.out'), 'w') as fh: fh.write('\n'.join(lines) + '\n')
            outs.append(keyed(lines))
        fb = 0
        for k in sorted(set().union(*outs)):
            rows_seen += 1
            got = [o[k] for o in outs if k in o]
            tab = [verdict(l) for l in got if table_ans(l) and status(l) in ('Checked', 'Refuted')]
            sym = [verdict(l) for l in got if sym_ans(l) and (status(l) in ('Checked', 'Refuted') or (status(l) == 'Conditional' and 'decision-diagram answer' in reason(l)))]
            if tab and sym:
                both += 1; fb += 1
                if tab[0] == sym[0]: agree += 1
                else: dis.append('%s %s: table %s, symbolic %s' % (f, k, tab[0], sym[0]))
        perfile.append('%s:%d' % (os.path.basename(f), fb))
    print('xcheck: %d files, %d CheckBlockPartition requests, %d answered by both engines, %d agree; per file: %s'
          % (len(files), rows_seen, both, agree, ' '.join(perfile)))
    report('Xcheck: table and symbolic agree on every CheckBlockPartition request both answer (%d)' % both, both > 0 and not dis, dis[:5] or 'no request answered by both')
dd = os.path.join(BD, 'table_symreq_dual'); shutil.rmtree(dd, ignore_errors=True); os.makedirs(dd)
open(os.path.join(dd, 'tp_dual_enumerated.metta'), 'w').write(to_table(open(os.path.join(FX, 'tp_dual.metta')).read()))
rc, lines = run(['--beyond-release', 'tp_dual_enumerated.metta'], dd)
report('dual (beyond, enumerated copy): dcalc exit 0, %d requests' % len(DUAL), rc == 0 and len(lines) == len(DUAL), (rc, len(lines)))
for i, (w, l) in enumerate(zip(DUAL, lines)):
    report('Dual (beyond): request %d %s, on the table engine, replayed' % (i + 1, w), verdict(l) == w and table_ans(l) and '(Replayed True)' in l, (status(l), obl(l), reason(l)[:160]))
print('run_table_symreq: %s' % ('PASS' if fails == 0 else 'FAIL (%d)' % fails))
sys.exit(1 if fails else 0)
