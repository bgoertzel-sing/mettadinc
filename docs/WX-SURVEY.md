# WX-SURVEY: why the e2e examples are still Unsupported (survey only)

## Summary
This survey asked why each Unsupported row in the end-to-end example tables (docs 03-06: ex1-ex4, ls, mg, wx) is refused, what fixing each cause would cost, and which order of work would unblock the most rows. I regenerated both tables on main 210ebdf. The order allowed 210ebdf or newer, and the hive gave 1379bdd3 as the base; I used 210ebdf. Release mode has 291 Unsupported rows and `--beyond-release` mode has 253. Every one of the 253 beyond-mode rows now has a cause chain in `evidence/wx-survey/cause_table.tsv`, with none left unclassified. I checked the root causes with survey-only probes on copies of the docs; `src/` is unchanged.

Most rows come down to a few language gaps. The biggest:
- Map calls and NatArith comparisons inside Cases/Body bodies.
- Parameterised maps: as port families, partially applied, or called from Bodies.
- Logic and Div in Graded modules.
- Subset predicates that aren't Cases maps.
- The Part II library stack: RationalArith, then Statistics, then For over infinite carriers.

I recommend this order: (1) map calls in bodies, (2) parameterised maps, (3) Graded logic/Div, (4) Subset bodies, (5) the ReceiptLedger ops. Leave the Part II stack until its design decisions are made: none of its 46 rows answers until all three layers exist. Open: 2 ex2 Conditional rows depend on the CaDiCaL/cake_lpr binaries, which are missing on this host.

## Method
- Regenerated release and beyond tables per doc set: `evidence/wx-survey/<doc>_{release,beyond}.tsv`.
- Unsupported counts, release -> beyond: ex1 61->61, ex2 9->9, ex3 32->32, ex4 36->28, ls 35->28, mg 85->75, wx 33->20. Totals: 291 -> 253.
- Classified the beyond rows by their first reason. For rows whose first reason is a gate (e.g. a library outside the release), I traced the source and ran probes on copies that remove that cause, to expose the cause behind it. `classify.py` produces `cause_table.tsv`. Working notes with source refs are in `causes.md`.
- Probes (`evidence/wx-survey/probes/`, run on copies): ex1_crisp, ex1_crisp_noobs, ex1_noif, ex1_noif_ctr, ex3_cases, mg_sym, mg_tick, ls_nat_st2, wx_nat, wx_nat_st. The NatArith swaps change semantics, so their answers only show which cause comes next; they are not valid results.

## Causes, rows and cost
"First" means the number of rows where this is the first reason given. "Any" means the number of rows whose cause chain includes it. Costs: S = under a day, M = a few days, L = a week or more, or a design decision is needed first. Source refs are in `causes.md`.

| cause | first | any | cost | what it is |
|---|---|---|---|---|
| C-LIB-RATIONALARITH | 46 | 46 | S gate + S/M ops | doc-proposed library, in neither registry nor M4_LIBS (ls 27, wx 19) |
| C-LIB-STATISTICS + C-STAT-NOIMPL | 0 | 24 | L | CheckStatistic exists only in the registry tables; there is no engine |
| C-FOR-NONSYM | 0 | 16 | L, design | (For $v C) over infinite carriers (Rational Days, Symbol All); families.c:206 |
| C-LOGIC-GRADED | 39 | 53 | S | If/Eq/And/Or/Not in Cases are lowered only for Crisp (model.c:219) |
| C-PROFILE-SPLIT | 0 | 32 | S | Observe with Values loads only in Graded modules |
| C-DIV-CASES | 0 | 46 | S | Div only on the Contracts Body path; eval_body in Cases has none |
| C-OP-POPCOUNT/BITOR, C-TOL-MEET | 14 | 14 | M | ops missing from src/dcalc (ex1 ReceiptLedger) |
| C-MAPCALL-CASES/BODY, C-NATARITH-*, C-LOGIC-BODY | 9+4+6+2 | 44 | M, high leverage | calls to Table/Cases maps, and Le/Lt/Min/Max/Sub, inside bodies; probe mg_tick answers 7 of 9 OpenItems rows |
| C-SUBSET-BODY | 23 | 23 | M | Subset predicate must be a Cases map (ex3) |
| C-FAMILY-PARTIAL | 21 | 33 | M | partial application such as (Kernel (step calm)), families.c:145 |
| C-PORT-MAP-NOBODY | 19 | 25 | S/M | a parameterised Cases map can't be a port's map, families.c:72 |
| C-BODY-FAMILY-CALL | 19 | 19 | M | a Body that calls a parameterised map, ops_contracts.c:94 |
| C-REQ-SYM-GATE | 15 | 15 | M/L | CheckInterpretation/CheckBlockPartition only via (Carriers Symbolic); probe mg_sym makes things worse (89 Unsupported), so a table-engine path is needed |
| C-MON-IMPORTED-CTX / NONENUM-CTX / SR | 7+1 | 8 | S/M | Monitors context carriers; ShiryaevRoberts not executed |
| C-SYM-* (ex2) | 9 | 9 | M-L, open-ended | M3 symbolic engine: InduceExact/Defects, BDD limits, reach carriers, >12 bits |
| small | 19 | 19 | S each | Parallel lib 3, bare Representation in InduceApprox 3, (Within d) 3, FindTransfers/TransportSkill not implemented 3, import inliner 2, BoundedSets 1, Bool encode 1, downstream 3 |

## Suggested task order
1. Map calls and NatArith comparisons inside Cases/Body bodies (M). Unblocks mg OpenItems/ItemGoals and is a prerequisite for 2-4.
2. Parameterised maps: port maps with Cases bodies, partial application, calls from a Body (M). About 59 first-cause rows (mg, ex4).
3. Graded logic + profile split + Div in Cases, done together (M). About 41 ex1 rows; probes show that any one alone lifts nothing.
4. Subset predicates as Body maps (M). 23 ex3 rows.
5. ReceiptLedger ops PopCount/BitOr/Meet (M). 14 rows.
6. Small items: Monitors context carriers, Parallel lib, bare rep, Within, inliner, missing transfer requests (S each).
7. Table-engine CheckInterpretation/CheckBlockPartition (M/L). 15 rows.
8. Part II stack, after the design decisions: RationalArith -> Statistics engine -> For over infinite carriers (L). 46 rows; none answers until all three layers exist.
9. M3 symbolic limits for ex2 (open-ended), last.
First-cause column sums to 253 (checked 21:28 against cause_table.tsv).
