# WX-SURVEY cost and order draft (21:25)
Columns: cause | first-cause rows | rows touched in any chain | cost | what lifting it unblocks
- C-LIB-RATIONALARITH | 46 (ls 27, wx 19) | 46 | S (registry + M4_LIBS) + S/M (rational Le/Lt/Min/Max on table engine) | only exposes C-LIB-STATISTICS / C-FOR-NONSYM / C-PORT-MAP-NOBODY behind it; no row answers on its own
- C-LIB-STATISTICS + C-STAT-NOIMPL | 0 | 24 | L (CheckStatistic engine; registry only today) | ls ~10 + wx 15 statistic rows
- C-FOR-NONSYM | 0 | 16 | L (symbolic families over infinite carriers; language decision first) | ls 14, wx 2
- C-LOGIC-GRADED + C-PROFILE-SPLIT + C-DIV-CASES | 39 | 53/32/46 | M combined (each one alone is S, but all three are needed: probes ex1_crisp/ex1_noif) | ex1 BeliefMemory/GentleMemory ~41 rows
- C-OP-POPCOUNT/BITOR/TOL-MEET | 14 | 14 | M (3 new ops + Graded tolerance meet) | ex1 ReceiptLedger 14
- C-MAPCALL-CASES (+C-MAPCALL-BODY, C-NATARITH-CASES/TYPEFORM: Le/Lt/Min/Max/Sub in Cases) | 9+4+6 | 44 | M; high leverage (probe mg_tick: 7 of 9 OpenItems rows answered) | mg OpenItems/ItemGoals/ContextBlock, ex3 MethodSystems
- C-SUBSET-BODY | 23 | 23 | M (Subset predicate as Body map, needs MAPCALL) | ex3 23
- C-FAMILY-PARTIAL | 21 | 33 | M (families.c:145 partial application) | ex4 21 + mg ContextBlock
- C-PORT-MAP-NOBODY | 19 | 25 | S/M (families.c:72 accept Cases/Table bodies for parameterised maps) | mg EvidenceMemory 19 + ls/wx 6
- C-BODY-FAMILY-CALL | 19 | 19 | M (contract engine and Body eval call parameterised maps) | mg MotivationGrid 7 + ContextBlock 12 (with MAPCALL/PARTIAL)
- C-REQ-SYM-GATE | 15 | 15 | M/L (table-engine CheckInterpretation/CheckBlockPartition; probe mg_sym shows the symbolic route is worse) | mg 15
- C-MON-IMPORTED-CTX / C-MON-NONENUM-CTX / C-MON-SR | 7+1 | 8 | S/M / S/M / M | ex4 7, wx 1
- C-SYM-* (REQ-NOIMPL 3, LIMITS 3, REACH 2, WIDE 1) | 9 | 9 | M to L, open-ended | ex2 9
- small: C-LIB-PARALLEL 3, C-INDUCE-BARE-REP 3, C-TRANSFER-WITHIN 3, C-REQ-NOT-IMPL 3 (FindTransfers/TransportSkill), C-IMPORT-INLINER 2, C-LIB-BOUNDEDSETS 1, C-BOOL-ENCODE 1, C-DOWNSTREAM 3
## Proposed task order (cheap + high leverage first)
1. map calls inside Cases/Body bodies + NatArith comparisons in Cases (MAPCALL-CASES/BODY, NATARITH-*): M, unblocks mg OpenItems/ItemGoals and is needed by 2-4.
2. parameterised maps: port families with Cases bodies, partial application, Body calls (PORT-MAP-NOBODY, FAMILY-PARTIAL, BODY-FAMILY-CALL): M, about 59 first-cause rows (mg, ex4).
3. Graded logic + profile split + Div in Cases (ex1): M, about 41 rows.
4. Subset predicates as Body maps (ex3): M, 23 rows.
5. ReceiptLedger ops PopCount/BitOr/Meet: M, 14 rows.
6. Monitors context carriers + small items (Parallel lib, bare rep, Within, inliner): S each.
7. Table-engine CheckInterpretation/CheckBlockPartition: M/L, 15 rows.
8. Part II stack, needs design decisions first: RationalArith -> Statistics engine -> For over infinite carriers: L, about 46 rows; no row answers until all three are done.
9. M3 symbolic limits (ex2): open-ended, last.
