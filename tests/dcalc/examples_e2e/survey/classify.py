#!/usr/bin/env python3
# WX-SURVEY: assign a cause chain to each beyond-mode Unsupported row (survey only)
import re, os, sys, collections
D = os.path.dirname(os.path.abspath(__file__))  # survey dir; all inputs/outputs relative to it
def probe(n):
    d = {}
    p = f'{D}/probes/{n}.out'
    if os.path.exists(p): fh = open(p, errors='replace')
    elif os.path.exists(p + '.gz'):
        import gzip; fh = gzip.open(p + '.gz', 'rt', errors='replace')  # large probes are committed gzipped
    else: return d
    for l in fh:
        if ' => (Result' not in l: continue
        lhs, rhs = l.split(' => ', 1); mod, req = (lhs.split(' ', 1) + [''])[:2]
        st = re.search(r'\(Status (\w+)\)', rhs); r = re.search(r'\(Reason "([^"]*)', rhs)
        d[(mod, req.strip())] = (st.group(1) if st else '?', r.group(1) if r else '')
    return d
RULES = [
 (r'library RationalArith', 'C-LIB-RATIONALARITH'), (r'library Statistics', 'C-LIB-STATISTICS'),
 (r'library BoundedSets', 'C-LIB-BOUNDEDSETS'), (r'library Parallel', 'C-LIB-PARALLEL'),
 (r'ShiryaevRoberts', 'C-MON-SR'), (r'\(For \$v C\) on a machine entry', 'C-FOR-NONSYM'),
 (r'map of port \S+ is not a declared map with a Body', 'C-PORT-MAP-NOBODY'),
 (r'CheckStatistic belongs to library Statistics', 'C-STAT-NOIMPL'),
 (r'Families: map \S+ applied to', 'C-FAMILY-PARTIAL'),
 (r'context carrier \S+ is imported', 'C-MON-IMPORTED-CTX'), (r'not an enumerated carrier', 'C-MON-NONENUM-CTX'),
 (r'request CheckInterpretation is outside', 'C-CHECKINTERP-NOHANDLER'),  # review-2 F7: no dispatch handler (ops_dispatch.c:44), not a symbolic gate
 (r'request CheckBlockPartition is outside', 'C-REQ-SYM-GATE'),
 (r'not implemented by the symbolic engine', 'C-SYM-REQ-NOIMPL'), (r'BDD limit', 'C-SYM-LIMITS'),
 (r'reach carrier is outside this step of M3', 'C-SYM-REACH-MACHINE'), (r'wider than 12 bits', 'C-SYM-WIDE'),
 (r'MethodSystem \S+: States Free', 'C-SUBSET-BODY;C-MAPCALL-CASES'),
 (r'bare Representation name', 'C-INDUCE-BARE-REP'),
 (r'outside the contract table engine', 'C-BODY-FAMILY-CALL'),
 (r'request \w+ is outside the M0 fragment', 'C-REQ-NOT-IMPL'),
 (r'premise', 'C-DOWNSTREAM'),
 (r'\(Within d\) tolerance', 'C-TRANSFER-WITHIN'), (r'import inliner copies only', 'C-IMPORT-INLINER'),
 (r'CheckSafety \S+: field Via', 'C-DOC-VIA-MISMATCH'),
 (r'Via: simulation \S+ targets', 'C-DOC-VIA-MISMATCH'),
]
def rule(doc, mod, r):
    if doc == 'ex1':
        # Review-2 finding 3: the engine's own first reason wins over the module-wide rule
        if re.search(r'InduceExact: the \(Output D Representation\) form is evaluated only on a \(Use Hyperseed\)', r): return 'C-INDUCE-OUTPUT-HYPERSEED'
        # Review-2 finding 5: per-row ReceiptLedger chains from belief_memory.metta l.201-300 (module reading, not probed):
        # observe maps ledger-strength/-confidence = tally-* o counts (PopCount l.210; If/Eq/Div in Cases l.211-214);
        # Machine Ledger has (Merge merge union) -> BitOr (l.224); SettledLedger has no Merge;
        # only the Implementations use OutputDistance TallyDistance -> Meet (l.245)
        # Review-3 finding 1: the state carrier is (BitVector 6) (All) (l.205) and the maps use SetBit/Slice/BitAnd
        # (l.210-254). model.c marks a BitVector carrier as not a table carrier (reviewer's synthetic modules: an identity
        # map on (BitVector 2) is refused 'outside the M0 fragment', the same map on an Enum carrier is Checked), so the
        # BitVectors table fragment (C-BV-TABLE) comes first in every ReceiptLedger chain.
        if mod == 'ReceiptLedger' and 'library' not in r:
            if 'CompactedSettled' in r: return 'C-BV-TABLE;C-OP-POPCOUNT;C-LOGIC-GRADED;C-DIV-CASES'
            if re.search(r'Representation (Counts|Compacted)\b', r): return 'C-BV-TABLE;C-OP-POPCOUNT;C-LOGIC-GRADED;C-DIV-CASES;C-OP-BITOR'
            return 'C-BV-TABLE;C-OP-POPCOUNT;C-OP-BITOR;C-TOL-MEET;C-LOGIC-GRADED;C-DIV-CASES'
        if mod in ('BeliefMemory', 'GentleMemory') and re.search(r'Machine Decide|StatusOnly', r): return 'C-LOGIC-GRADED'
        if mod in ('BeliefMemory', 'GentleMemory') and re.search(r'Representation|Machine Report', r) and 'bare' not in r:
            return 'C-LOGIC-GRADED;C-PROFILE-SPLIT;C-DIV-CASES'
    if doc == 'mg':
        if mod == 'ContextBlock' and 'Representation' in r: return 'C-BODY-FAMILY-CALL;C-MAPCALL-CASES;C-FAMILY-PARTIAL'
        if mod == 'OpenItems' and re.search(r'Representation|Machine', r): return 'C-MAPCALL-CASES'
        if mod == 'ItemGoals':
            if 'days-left' in r: return 'C-NATARITH-TYPEFORM'
            if re.search(r'uses nag|calls map|Body uses', r): return 'C-MAPCALL-BODY'
            if 'Observe port' in r: return 'C-BOOL-ENCODE'
            for k, c in (('Cap3', 'C-NATARITH-CASES'), ('DaysGoal', 'C-NATARITH-TYPEFORM'), ('BenFirstGoal', 'C-MAPCALL-BODY'), ('ToDeadline', 'C-NATARITH-CASES'), ('NagByDeadline', 'C-NATARITH-CASES'), ('AntiAsNag', 'C-LOGIC-BODY;C-MAPCALL-BODY'), ('AntiNagGoal', 'C-LOGIC-BODY;C-MAPCALL-BODY')):
                if re.search(r'\b' + k + r'\b', r): return c
            if re.search(r'Cap3|DaysGoal|ToDeadline|NagByDeadline', r): return 'C-NATARITH-TYPEFORM'
            if 'BenFirstGoal' in r: return 'C-MAPCALL-BODY'
            if re.search(r'AntiAsNag|AntiNagGoal', r): return 'C-LOGIC-BODY'
    for pat, c in RULES:
        if re.search(pat, r): return c
    return 'C-UNCLASSIFIED'
# Review-1 finding 1: later causes found by reading modules/src (not probed) -> status 'suspected'
def _r(a, b): return range(a, b + 1)
EXTRA = {}
for i in _r(39, 41): EXTRA[('ex1', i)] = 'C-LOGIC-GRADED;C-PROFILE-SPLIT'
for i in _r(45, 47): EXTRA[('ex1', i)] = 'C-LOGIC-GRADED;C-PARALLEL-NOHANDLER'
EXTRA[('ls', 10)] = 'C-LIB-STATISTICS;C-STAT-NOIMPL'
for i in (5, 20, 21, 23, 29, 30, 31, 32): EXTRA[('ex3', i)] = 'C-SUBSET-BODY;C-MAPCALL-CASES'
for i in _r(1, 21): EXTRA[('ex4', i)] = 'C-DECISIONPROCESS-NOHANDLER;C-LAW-MAPCALL'  # review-4 F1: kernels/reward laws call maps (and Families Switch) inside Coin/Image/Indep; stoch.c:804/808 refuse that
for i in (6, 11): EXTRA[('ex4', i)] += ';C-CHECKOPTIMAL-NOHANDLER'
EXTRA[('ex4', 15)] += ';C-PULLBACK-NOHANDLER'
for i in _r(70, 77): EXTRA[('mg', i)] = 'C-NATARITH-CASES;C-MAPCALL-BODY'  # review-2 F7: first cause now comes from the reason pattern
for i in (81, 82): EXTRA[('mg', i)] = 'C-BODY-FAMILY-CALL'
for i in (10, 11): EXTRA[('mg', i)] = 'C-MAPCALL-BODY'
mid = {'ls': probe('ls_nat'), 'wx': probe('wx_nat')}
tick = probe('mg_tick')
later = {'ls': probe('ls_nat_st2'), 'wx': probe('wx_nat_st')}
out = open(f'{D}/cause_table.tsv', 'w'); out.write('doc\tidx\tmodule\trequest\tcause_chain\tfirst_reason\tchain_status\tdeferred_libs\n')
cnt = collections.Counter(); unc = []
for l in open(f'{D}/unsupported_beyond.tsv'):
    f = l.rstrip('\n').split('\t')
    if len(f) < 5: continue
    doc, idx, mod, req, r = f[:5]
    c = rule(doc, mod, r)
    if doc in later and c.startswith('C-LIB-RATIONALARITH'):
        st, r2 = later[doc].get((mod, req), ('?', ''))
        st1, r1 = mid[doc].get((mod, req), ('?', ''))
        c += ';C-LIB-STATISTICS' if ('Statistic' in req or 'library Statistics' in r1) else ''
        if st == 'Unsupported': c += ';' + rule(doc, mod, r2)
        elif st == 'InvalidInput' and 'belongs to library Statistics' in r2: c += ';C-STAT-NOIMPL'
        elif st == '?': c += ';C-LATER-UNKNOWN'
    probed = doc in later and c.startswith('C-LIB-RATIONALARITH')
    k = (doc, int(idx))
    if k in EXTRA: c += ';' + EXTRA[k]; status = 'suspected'
    else: status = 'probed' if probed else 'first-only'
    # Review-3 finding 6: 'first-only' means exactly one known cause; a longer chain taken from reading is 'suspected'
    if status == 'first-only' and ';' in c: status = 'suspected'
    # Review-3 finding 6: OpenItems rows the mg_tick probe answered are 'probe-answered'; the 2 still refused are 'probed'
    if doc == 'mg' and mod == 'OpenItems':
        st3 = tick.get((mod, req), ('?', ''))[0]
        if st3 in ('Checked', 'Refuted'): status = 'probe-answered'
        elif st3 == 'Unsupported': status = 'probed'
    # Review-2 finding 1: andy approved admitting RationalArith (order blocker list), so only Statistics, Parallel and BoundedSets are deferred
    DEF = {'C-LIB-STATISTICS': 'Statistics', 'C-LIB-PARALLEL': 'Parallel', 'C-LIB-BOUNDEDSETS': 'BoundedSets'}
    dl = ','.join(v for k, v in DEF.items() if k in c.split(';')) or '-'
    cnt['deferred:' + dl] += 1
    out.write('\t'.join([doc, idx, mod, req, c, r[:300], status, dl]) + '\n')
    cnt['status:' + status] += 1
    for x in c.split(';'): cnt[x] += 1
    if 'UNCLASSIFIED' in c: unc.append((doc, idx, mod, r[:150]))
for k, v in cnt.most_common(): print(v, k)
print('unclassified', len(unc))
for u in unc[:25]: print(*u, sep=' | ')
