#!/usr/bin/env python3
"""t-2026-12-19-mettadinc-wx-residue step 4: write tests/dcalc/examples_e2e/RESIDUE.md, one line per row that is
Unsupported in beyond mode at head (examples_e2e/out/*_beyond.tsv), each with exactly one reason class:
  (a) needs an artifact Ben said does not exist (OmegaPLN, MeTTaProN, the omegaPLN adapter, the Hyperseed registry)
  (b) a library andy deferred (Decision 4: Parallel, BoundedSets)
  (c) approved by andy 12-19, step 15 builds it (T-FOR-NONSYM: a For over a non-symbol carrier, beyond release only)
  (d) other: the missing piece and an estimate.
A row matched by no rule, or by more than one, stops the script (exit 1): no row is classed by default."""
import collections, csv, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
E2E = os.path.abspath(os.path.join(HERE, '..', 'examples_e2e'))
DOCS = ['ex1', 'ex2', 'ex3', 'ex4', 'ls', 'mg', 'wx']
DOCNAME = {'ex1': 'doc03 ex1', 'ex2': 'doc03 ex2', 'ex3': 'doc03 ex3', 'ex4': 'doc03 ex4', 'ls': 'doc05', 'mg': 'doc04', 'wx': 'doc06'}
BODY = 'the M0 Body evaluator admits Tuple, Add and Mul only (model.c)'
# (class, reason regex, missing piece or reason text, estimate)
RULES = [
    ('a', r'MeTTaProN|OmegaPLN|omegaPLN|Hyperseed registry', 'needs an artifact Ben said does not exist', '-'),
    ('b', r'^library (Parallel|BoundedSets) is outside the first release', 'library {0} (Decision 4: "Parallel and BoundedSets still wait")', '-'),
    ('c', r'^Families: \(For \$v C\) on a machine entry needs a symbol carrier C$', 'T-FOR-NONSYM: a For over a non-symbol carrier; approved by andy 12-19, step 15 builds it', '-'),
    # t-2026-12-19-mettadinc-wx-for-nonsym: the symbolic-For path (docs/FOR_SYMBOLIC.md) builds CheckNow/CheckUpdates; it names the other requests
    ('d', r'^symbolic For \(beyond release\): (CheckSimulation|CheckSafety) on a machine with', 'symbolic {0} over a For family on a real carrier: (Matching Stutter) simulation obligations, two of them nonlinear (the evidence update multiplies the state c by the parameter lambda, W05 l.1733-1735), which dcalc-lra (linear) cannot decide; CheckSafety transfers along that simulation', '3-5 days (needs a nonlinear procedure)'),
    # T-LS-MOTIVATION (t-2026-12-23-mettadinc-wx-ls-motivation, docs/LS_MOTIVATION.md) builds CheckBlockPartition and CheckImplementation there: ls 26-30 are answered
    ('d', r'a rational left the 64-bit exact range', 'exact rationals wider than 64 bits in the graded engine (DcRat is int64/int64)', '1-2 days'),
    ('d', r'more than 256 states is outside the M2 table engine', 'an M2 engine for more than 256 states (the M2 tables are n x n and capped at 256; the machine has 3^6 = 729 states)', '3-5 days'),
    ('d', r'behavioral claims on a machine with Merge ports are outside the M2 fragment', 'behavioral (word) defects on a machine with Merge ports: the M2 words are Action words; the documents give no word semantics for Merge', '1-2 days once the semantics is written'),
    ('d', r'Ideal/Actual Map fork-union is declared or imported but outside', 'a fork-union Map as Ideal/Actual in CheckImplementation (the implementation engine takes single-state maps)', '1-2 days'),
    ('d', r'\(Pairs ([\w-]+)\) restricts the claim', 'CheckImplementation restricted by (Pairs {0}): the engine checks every pair, not a predicate-restricted set', '1 day'),
    ('d', r'\(GaugeFrom \.\.\.\) is not evaluated by the transfer table engine', '(GaugeFrom ..) in the transfer table engine: a gauge transported from one member', '1-2 days'),
    ('d', r'graded member tolerance \(crisp 0/1 degrees only\)', 'graded member tolerances in KernelOf: the kernel engines take crisp 0/1 degrees only', '2-3 days'),
    ('d', r'premise Derive (\w+) is outside the M2 fragment$', 'built on Derive {0}, which is itself Unsupported (see its row); no further piece once that row is built', '-'),
    ('d', r'search (\w+) is outside the M2 fragment$', 'the {0} search in WeakestWithin (only Exhaustive is built, ops_weakest.c)', '1 day'),
    ('d', r'defect kind (\w+) is outside the M2 fragment$', 'the {0} defect kind in WeakestWithin (not lowered to the M2 engine)', '1-2 days'),
    ('d', r'is outside the M[02] fragment: (.+)$', 'lowering: {0}', '0.5-1 day'),
]
# Rows whose refusal names only the declaration (dcalc gives no finer reason): the piece is read from the module
# source.  Keyed by (doc, row); the gate below checks that the refusal still has the expected terse form.
ANNOT = {}
# T-MG-LOWERING (t-2026-12-20-mettadinc-wx-mg-lowering) lowered mg 12-23, 57-61, 63, 67-69, 71, 74, 75 and, as a side
# effect, 27, 34-36; mg 24, 37, 39 and 42 now reach the M2 state cap (RULES above).  Their annotations are removed:
# none of these rows has a terse refusal any more.
# T-M2-LARGE (t-2026-12-23-mettadinc-wx-m2-large) answers those cap rows beyond release (cap 1024); the rule above
# for 'more than 256 states' stays for any row that still reaches a 256 guard.
TERSE = r'^(\w+): (Representation|Machine) \S+ is outside the M[02] fragment$'

def classify(doc, row, reason):
    hits = []
    for cls, rx, piece, est in RULES:
        m = re.search(rx, reason)
        if m: hits.append((cls, piece.format(*m.groups(), *([''] * 3)) if '{' in piece else piece, est))
    if (doc, row) in ANNOT:
        if not re.search(TERSE, reason): return None, 'annotation for %s %d but the refusal is not terse: %s' % (doc, row, reason)
        hits.append(('d', ANNOT[(doc, row)][0], ANNOT[(doc, row)][1]))
    return (hits[0], None) if len(hits) == 1 else (None, '%d rules match %s %d: %s' % (len(hits), doc, row, reason))

def main():
    out, bad, cnt = [], [], collections.Counter()
    per = collections.defaultdict(collections.Counter)
    for doc in DOCS:
        with open(os.path.join(E2E, 'out', '%s_beyond.tsv' % doc)) as fh: rows = list(csv.reader(fh, delimiter='\t'))[1:]
        for i, r in enumerate(rows, 1):
            if r[2] != 'Unsupported': continue
            hit, err = classify(doc, i, r[3])
            if err: bad.append(err); continue
            cls, piece, est = hit
            cnt[cls] += 1; per[doc][cls] += 1
            out.append('| %s | %d | %s | `%s` | %s | %s | %s |' % (doc, i, r[0], r[1].replace('|', '\\|'), cls, piece.replace('|', '\\|'), est))
    if bad:
        print('\n'.join(bad)); sys.exit(1)
    L = ['# Rows still Unsupported at head (beyond release)', '',
         'Written by `tests/dcalc/wx_residue/make_residue.py` from `out/*_beyond.tsv` (worked examples step 14, T-RESIDUE).',
         'One line per Unsupported row, with exactly one reason class:',
         '(a) needs an artifact Ben said does not exist; (b) a library andy deferred (Parallel, BoundedSets);',
         '(c) approved by andy 12-19, step 15 builds it (T-FOR-NONSYM); (d) other, with the missing piece and an estimate.',
         'Class (d) pieces come from the refusal text. Where the refusal names only the declaration, the piece comes from the module source, and the line says "source reading".', '',
         '## Counts', '', '| document | a | b | c | d | total |', '|---|---|---|---|---|---|']
    for doc in DOCS:
        c = per[doc]; L.append('| %s (%s) | %d | %d | %d | %d | %d |' % (doc, DOCNAME[doc], c['a'], c['b'], c['c'], c['d'], sum(c.values())))
    L.append('| all | %d | %d | %d | %d | %d |' % (cnt['a'], cnt['b'], cnt['c'], cnt['d'], sum(cnt.values())))
    L += ['', '## Rows', '', '| doc | row | module | request | class | reason or missing piece | estimate |', '|---|---|---|---|---|---|---|'] + out
    L += ['', '## Refused WeakestWithin forms that no document row uses (docs/WEAKEST_CODES.md)', '',   # T-EX1-FEWEST
          '| form | answer | missing piece |', '|---|---|---|',
          '| `(Objective Codes)` with `(Search Greedy)` | Unsupported | the documents define greedy search for the weakness objective only |',
          '| `(Family F)` with `(Kind Radius)`, `(Search Greedy)` or the weakness objective | Unsupported | the documents run families with the codes objective only |',
          '| `(IntervalProduct C C (Tied False))` or two different carriers | Unsupported | 2^30 members at ex1 size: needs a search that is not enumeration |',
          '| a family with no member within the bound | Unsupported | an answer form for an empty frontier |',
          '| `(Objective Codes)` where the clique is smaller than the fewest codes and no proof backend is configured | Unsupported | the pinned solver and checker |']
    open(os.path.join(E2E, 'RESIDUE.md'), 'w').write('\n'.join(L) + '\n')
    print('RESIDUE.md: %d rows (a %d, b %d, c %d, d %d)' % (sum(cnt.values()), cnt['a'], cnt['b'], cnt['c'], cnt['d']))
main()
