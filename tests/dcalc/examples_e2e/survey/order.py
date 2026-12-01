# WX-SURVEY: task order, survey only.
# A row is "lifted" when every cause in its KNOWN chain is covered. For first-only and suspected chains this is an
# UPPER BOUND (a later cause may remain). Counts are split by chain_status.
# Review 3, finding 3: the primary order is greedy by newly lifted rows PER UNIT OF WORK (cost S=1, S-M=1.5, M=2,
# M-L=3, L=4). The raw-row greedy order is printed after it for comparison, together with rows unlocked by each task alone.
# Review 3, finding 4: rows that need a missing artifact (Hyperseed registry/M7) are not ranked; they stay Unsupported.
import collections, os
W = {'S': 1, 'S-M': 1.5, 'M': 2, 'M-L': 3, 'L': 4}
T = {  # task: (cost, causes)
 'T-MAPCALL (map calls in bodies: plain/param/partial/ports/Subset)': ('M', 'C-MAPCALL-CASES C-MAPCALL-BODY C-BODY-FAMILY-CALL C-FAMILY-PARTIAL C-PORT-MAP-NOBODY C-SUBSET-BODY'),
 'T-GRADED (If/Eq/And + Div + NatArith heads in Graded/type-form/Body)': ('M', 'C-LOGIC-GRADED C-PROFILE-SPLIT C-DIV-CASES C-LOGIC-BODY C-NATARITH-TYPEFORM C-NATARITH-CASES C-BOOL-ENCODE'),
 'T-RATARITH (RationalArith library, table engine)': ('S-M', 'C-LIB-RATIONALARITH'),
 'T-BVTABLE (BitVectors fragment on the table engine: carrier enumeration, SetBit/Slice/BitAnd, PopCount/BitOr, Meet)': ('L', 'C-BV-TABLE C-OP-POPCOUNT C-OP-BITOR C-TOL-MEET'),
 'T-MON (imported/non-Enum context, SR scheme)': ('S-M', 'C-MON-IMPORTED-CTX C-MON-NONENUM-CTX C-MON-SR'),
 'T-TABLE-SYMREQ (CheckBlockPartition on table engine)': ('M-L', 'C-REQ-SYM-GATE'),
 'T-FOR-NONSYM (For over infinite carriers)': ('L', 'C-FOR-NONSYM'),
 'T-TRANSFER (Within d, import inliner, FindTransfers/TransportSkill)': ('S-M', 'C-TRANSFER-WITHIN C-IMPORT-INLINER C-REQ-NOT-IMPL'),
 'T-SMALL (InduceApprox on a bare Representation; ex1 39-41)': ('S', 'C-INDUCE-BARE-REP'),
 'T-DPROC (DecisionProcess handler, CheckOptimal, PullbackPolicy)': ('L', 'C-DECISIONPROCESS-NOHANDLER C-CHECKOPTIMAL-NOHANDLER C-PULLBACK-NOHANDLER'),
 'T-LAWMAP (map calls and Families Switch inside law terms, stoch.c Laws fragment)': ('M-L', 'C-LAW-MAPCALL'),
 'T-CHECKINTERP (CheckInterpretation/Consumer handler; new feature)': ('L', 'C-CHECKINTERP-NOHANDLER'),
 'T-SYM (M3 symbolic limits/requests)': ('M-L', 'C-SYM-REQ-NOIMPL C-SYM-LIMITS C-SYM-REACH-MACHINE C-SYM-WIDE'),
}
ARTIFACT = {'C-INDUCE-OUTPUT-HYPERSEED': 'Hyperseed registry (M7)'}
rows = [l.rstrip('\n').split('\t') for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cause_table.tsv'))][1:]
deferred = [r for r in rows if r[7] != '-']
print('DEFERRED bucket (needs a library outside M4_LIBS; not ranked):', len(deferred), dict(collections.Counter(r[7] for r in deferred)))
rows = [r for r in rows if r[7] == '-']
art = [r for r in rows if set(r[4].split(';')) & set(ARTIFACT)]
print('MISSING-ARTIFACT bucket (stays Unsupported; not ranked):', len(art), [f'{r[0]} {r[1]}: ' + ARTIFACT[c] for r in art for c in r[4].split(';') if c in ARTIFACT])
rows = [r for r in rows if r not in art]
chains = [(r[0], r[6], set(r[4].split(';')) - {'C-DOWNSTREAM'}) for r in rows]
cs = lambda t: set(T[t][1].split())
lift = lambda cov: [x for x in chains if x[2] and x[2] <= cov]
print('\nRows unlocked by each task ALONE (all other causes still present):')
for t in T: print(f'  {len(lift(cs(t))):3d}  {T[t][0]:3s}  {t.split(" ")[0]}')
# Review 4, finding 1: some rows need two tasks together (ex4 1-21 need T-DPROC AND T-LAWMAP). The primary order also
# considers pairs whose joint gain exceeds the sum of their single gains, costed as the sum of both units of work.
import itertools
def greedy(title, key, pairs=False):
    print('\n' + title)
    done = set(); left = list(T); n0 = 0; k = 0
    while left:
        g1 = lambda c: len(lift(done | set().union(*(cs(t) for t in c)))) - n0
        cands = [(t,) for t in left]
        if pairs: cands += [c for c in itertools.combinations(left, 2) if g1(c) > g1(c[:1]) + g1(c[1:])]
        wt = lambda c: sum(W[T[t][0]] for t in c)
        best = max(cands, key=lambda c: (key(g1(c), wt(c)), -wt(c)))
        cov = done | set().union(*(cs(t) for t in best)); new = [x for x in lift(cov) if not x[2] <= done]
        k += 1; n = n0 + len(new)
        print(f'{k:3d} {len(new):4d} +rows (cum {n:3d}) cost {"+".join(T[t][0] for t in best):3s} rows/unit {len(new)/wt(best):5.1f}  {" + ".join(best)}  {dict(collections.Counter(x[1] for x in new))} {dict(collections.Counter(x[0] for x in new))}')
        done = cov; n0 = n
        for t in best: left.remove(t)
greedy('PRIMARY ORDER: greedy by newly lifted rows per unit of work (pairs that only lift rows together are costed jointly)', lambda g, w: g / w, pairs=True)
greedy('COMPARISON: greedy by raw newly lifted rows (review-2 order, single tasks only)', lambda g, w: g)
print('\ndownstream-only rows', sum(1 for x in chains if not x[2]))
