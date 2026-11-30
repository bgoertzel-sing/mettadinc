# WX-SURVEY: greedy task order = rows whose KNOWN chain is covered, survey only.
# Review-1: chains marked first-only list only the engine's first refusal, so for those rows
# 'lifted' is an UPPER BOUND (a later cause may remain). Counts are split by chain_status.
import collections, os
T = {
 'T-MAPCALL (map calls in bodies: plain/param/partial/ports/Subset)': 'C-MAPCALL-CASES C-MAPCALL-BODY C-BODY-FAMILY-CALL C-FAMILY-PARTIAL C-PORT-MAP-NOBODY C-SUBSET-BODY',
 'T-GRADED (If/Eq/And + Div + NatArith heads in Graded/type-form/Body)': 'C-LOGIC-GRADED C-PROFILE-SPLIT C-DIV-CASES C-LOGIC-BODY C-NATARITH-TYPEFORM C-NATARITH-CASES C-BOOL-ENCODE',
 'T-RATARITH (RationalArith library, table engine)': 'C-LIB-RATIONALARITH',
 'T-STATS (Statistics library + CheckStatistic)': 'C-LIB-STATISTICS C-STAT-NOIMPL',
 'T-BITOPS (PopCount/BitOr/Meet)': 'C-OP-POPCOUNT C-OP-BITOR C-TOL-MEET',
 'T-MON (imported/non-Enum context, SR scheme)': 'C-MON-IMPORTED-CTX C-MON-NONENUM-CTX C-MON-SR',
 'T-TABLE-SYMREQ (CheckInterpretation/BlockPartition on table engine)': 'C-REQ-SYM-GATE',
 'T-FOR-NONSYM (For over infinite carriers)': 'C-FOR-NONSYM',
 'T-TRANSFER (Within d, import inliner, FindTransfers/TransportSkill)': 'C-TRANSFER-WITHIN C-IMPORT-INLINER C-REQ-NOT-IMPL',
 'T-SMALL (Parallel lib+machine handler, BoundedSets, InduceApprox bare rep)': 'C-LIB-PARALLEL C-PARALLEL-NOHANDLER C-LIB-BOUNDEDSETS C-INDUCE-BARE-REP',
 'T-DPROC (DecisionProcess handler, CheckOptimal, PullbackPolicy)': 'C-DECISIONPROCESS-NOHANDLER C-CHECKOPTIMAL-NOHANDLER C-PULLBACK-NOHANDLER',
 'T-CHECKINTERP (CheckInterpretation/Consumer handler; new feature)': 'C-CHECKINTERP-NOHANDLER',
 'T-SYM (M3 symbolic limits/requests)': 'C-SYM-REQ-NOIMPL C-SYM-LIMITS C-SYM-REACH-MACHINE C-SYM-WIDE',
}
rows = [l.rstrip('\n').split('\t') for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cause_table.tsv'))][1:]
deferred = [r for r in rows if len(r) > 7 and r[7] != '-']
print('DEFERRED bucket (needs a library outside M4_LIBS; not ranked):', len(deferred), dict(collections.Counter(r[7] for r in deferred)))
rows = [r for r in rows if not (len(r) > 7 and r[7] != '-')]
chains = [(r[0] + ':' + (r[6] if len(r) > 6 else '?'), set(r[4].split(';')) - {'C-DOWNSTREAM'}) for r in rows]
done = set(); left = dict(T); n0 = 0
while left:
    best = max(left, key=lambda t: sum(1 for d, c in chains if c and c <= done | set(left[t].split())) )
    cov = done | set(left[best].split())
    n = sum(1 for d, c in chains if c and c <= cov)
    per = collections.Counter(d.split(':')[1] for d, c in chains if c and c <= cov and not c <= done)
    print(f'{n-n0:4d} +rows (cum {n:3d}) {best}  {dict(per)}')
    done = cov; n0 = n; del left[best]
print('downstream-only rows', sum(1 for d, c in chains if not c))
