#!/usr/bin/env python3
# WX-SURVEY: assign a cause chain to each beyond-mode Unsupported row (survey only)
import re, os, sys, collections
W = '/hive/protomega2/work/tmp/wxs'
def probe(n):
    d = {}
    p = f'{W}/probe/{n}.out'
    if not os.path.exists(p): return d
    for l in open(p, errors='replace'):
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
 (r'request (CheckInterpretation|CheckBlockPartition) is outside', 'C-REQ-SYM-GATE'),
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
        if mod == 'ReceiptLedger' and 'library' not in r: return 'C-OP-POPCOUNT;C-OP-BITOR;C-TOL-MEET;C-LOGIC-GRADED;C-DIV-CASES'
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
mid = {'ls': probe('ls_nat'), 'wx': probe('wx_nat')}
later = {'ls': probe('ls_nat_st2'), 'wx': probe('wx_nat_st')}
out = open(f'{W}/work/cause_table.tsv', 'w'); out.write('doc\tidx\tmodule\trequest\tcause_chain\tfirst_reason\n')
cnt = collections.Counter(); unc = []
for l in open(f'{W}/work/unsupported_beyond.tsv'):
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
    out.write('\t'.join([doc, idx, mod, req, c, r[:300]]) + '\n')
    for x in c.split(';'): cnt[x] += 1
    if 'UNCLASSIFIED' in c: unc.append((doc, idx, mod, r[:150]))
for k, v in cnt.most_common(): print(v, k)
print('unclassified', len(unc))
for u in unc[:25]: print(*u, sep=' | ')
