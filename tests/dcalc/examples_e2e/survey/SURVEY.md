# WX-SURVEY: why 253 worked-example requests come back Unsupported (t-2026-11-30-mettadinc-wx-survey)

## Summary

Asked: classify every request of Ben's worked examples (docs 03-06) that dcalc answers `Unsupported`, find the
cause chain behind each, cost the causes and propose a task order. Survey only: no `src/` change.

Answer: the 253 beyond-release Unsupported rows (ex1 61, ex2 9, ex3 32, ex4 28, ls 28, mg 75, wx 20) come down to
35 causes, which group into 11 candidate tasks. Two engine gaps dominate. Map calls inside bodies come first: a
Cases body that calls another map, a Body that calls a parameterised map, partially applied families, ports and
Subset predicates built from Cases maps. Fixing that, with no other change, fully lifts 95 rows (ex3, ex4, mg).
Graded-profile arithmetic comes second: If/Eq/And and Div in Cases, NatArith heads in type-form maps. It lifts a
further 48 rows (ex1, mg). The PROPOSED libraries RationalArith and Statistics block 46 of the 48 ls/wx rows (the other two: BoundedSets, ShiryaevRoberts). Neither
library is registered at all, and CheckStatistic has no engine. Those rows also need `For` over infinite carriers,
which is large symbolic work. Release mode leaves 38 more rows Unsupported (ex4 8, ls 7, mg 10, wx 13).

Open: cause chains are lower bounds. Where a later cause could only be exposed by changing `src/`, it is marked
"suspected". Two ex2 Conditional rows could not be rerun because the CaDiCaL/cake_lpr binaries are missing on this
host. One ls request (LiveArbitration CheckSafety, Via mismatch) looks like a document error.

## Base and method

- Base: `main` 210ebdf. The order allowed 210ebdf or newer, so I used that rather than the 1379bdd3 named in the
  hive record. `dcalc` was built from it. The regenerated tables matched the committed `out/` except for the 2 ex2
  Conditional rows (no proof backend on this host).
- `cause_table.tsv`: one line per beyond-mode Unsupported row (doc, idx, module, request, cause chain, first reason).
- `classify.py`: the rules that map the engine reason, and probe results, to cause ids.
- `order.py`: a greedy task order by rows *fully* lifted, meaning every cause in the row's chain is covered.
- `run_probe.sh`: copies a bundle, applies one `sed` edit to the copy and reruns `dcalc --beyond-release`. Probes
  only expose the next cause. Answers from edited copies (e.g. RationalArith swapped for NatArith) are not valid
  answers. The scripts use the host paths under `work/tmp/wxs`, so they are a record of what was run rather than
  a portable harness.

## Cause catalogue

Rows = beyond-mode Unsupported rows whose chain contains the cause (a row can count under several causes).
Cost: S = under a day, local change; M = 1-3 days, new evaluator path + tests; L = new engine/backend work.

| Cause | Rows | Docs | Where | Cost |
|---|---|---|---|---|
| C-LOGIC-GRADED: If/Eq/And/Or/Not in a Cases body lowered only in Crisp | 53 | ex1 | model.c:219 | S |
| C-DIV-CASES: Div only on the Contracts `(Body ($x) e)` path (eval_rat_body), not in Cases | 46 | ex1 | model.c:456/892 | S-M |
| C-LIB-RATIONALARITH: doc-PROPOSED library, not in registry or M4_LIBS | 46 | ls wx | admit.c:1119 | S gate + M ops |
| C-MAPCALL-CASES: eval_body has no call to another (Cases/Table) map | 44 | ex3 mg | model.c:158 | M |
| C-FAMILY-PARTIAL: `(step calm)` / `(latest F)` partial application refused | 33 | ex4 mg | families.c:145 | M |
| C-PROFILE-SPLIT: `(Observe l m (Values ..))` Graded-only vs logic Crisp-only | 32 | ex1 | model.c:980 | S (with C-LOGIC-GRADED) |
| C-PORT-MAP-NOBODY: parameterised Cases map used as a port family | 25 | mg ls wx | families.c:72/229 | S-M |
| C-LIB-STATISTICS + C-STAT-NOIMPL: library unregistered, CheckStatistic has no handler | 37 / 24 | ls wx | registry only | L |
| C-SUBSET-BODY: Subset carrier predicate must be a Cases map | 23 | ex3 | model.c:300 | S (needs MAPCALL) |
| C-BODY-FAMILY-CALL: Body calling a parameterised map, e.g. `(decide floor ..)` | 19 | mg | ops_contracts.c:94 | M |
| C-FOR-NONSYM: `(For $v C)` with C infinite (Rational subset, Symbol All) | 16 | ls wx | families.c:207 | L |
| C-REQ-SYM-GATE: CheckInterpretation/CheckBlockPartition only via `(Carriers Symbolic)`; probe shows the symbolic backend then rejects mg carriers | 15 | mg | ops_dispatch.c:48 | M-L |
| C-OP-POPCOUNT / C-OP-BITOR / C-TOL-MEET: ops absent from src/dcalc | 14 each | ex1 | - | M |
| C-MAPCALL-BODY, C-LOGIC-BODY, C-NATARITH-TYPEFORM/-CASES, C-BOOL-ENCODE | 6/2/3/3/1 | mg | model.c type-form path | S each |
| C-MON-IMPORTED-CTX / C-MON-NONENUM-CTX / C-MON-SR | 5/2/1 | ex4 wx | ops monitors | S/S/M |
| C-TRANSFER-WITHIN / C-IMPORT-INLINER / C-REQ-NOT-IMPL (FindTransfers, TransportSkill) | 3/2/3 | ex3 | ops_transfers.c | S/S/M |
| C-LIB-PARALLEL / C-LIB-BOUNDEDSETS / C-INDUCE-BARE-REP | 3/1/3 | ex1 ls | admit.c:1119 | S/M/S |
| C-SYM-REQ-NOIMPL / -LIMITS / -REACH-MACHINE / -WIDE (M3 symbolic engine) | 3/3/2/1 | ex2 | ops_sym.c | M-L |
| C-DOWNSTREAM: only a premise row is Unsupported | 3 | ex1 ex3 | - | none |

## Proposed task order

The ranking is greedy. At each step it picks the task that brings the most rows to a fully lifted state, meaning
every cause in the row's chain is covered (from `order.py`, saved in `order_out.txt`). "Lifted" means the engine
gets past every known cause. It does not promise a Checked answer.

| # | Task | Causes covered | +Rows (cum) | Docs | Cost |
|---|---|---|---|---|---|
| 1 | T-MAPCALL: map calls in bodies (plain, parameterised, partial, port families, Subset predicates) | MAPCALL-CASES/-BODY, BODY-FAMILY-CALL, FAMILY-PARTIAL, PORT-MAP-NOBODY, SUBSET-BODY | 95 (95) | ex3 23, ex4 21, mg 51 | M-L |
| 2 | T-GRADED: logic + Div + NatArith heads in Graded Cases / type-form / Body maps | LOGIC-GRADED, PROFILE-SPLIT, DIV-CASES, LOGIC-BODY, NATARITH-*, BOOL-ENCODE | 48 (143) | ex1 39, mg 9 | M |
| 3 | T-TABLE-SYMREQ: CheckInterpretation / CheckBlockPartition on the table engine | REQ-SYM-GATE | 15 (158) | mg | M-L |
| 4 | T-BITOPS: PopCount, BitOr, Meet tolerance | OP-POPCOUNT, OP-BITOR, TOL-MEET | 14 (172) | ex1 | M |
| 5 | T-SYM: M3 symbolic requests/limits | SYM-* | 9 (181) | ex2 | M-L |
| 6 | T-MON: imported / non-Enum monitor contexts, ShiryaevRoberts | MON-* | 8 (189) | ex4 7, wx 1 | S-M |
| 7 | T-TRANSFER: (Within d), import inliner, FindTransfers/TransportSkill | TRANSFER-WITHIN, IMPORT-INLINER, REQ-NOT-IMPL | 8 (197) | ex3 | S-M |
| 8 | T-SMALL: Parallel, BoundedSets, InduceApprox on a bare Representation | LIB-PARALLEL, LIB-BOUNDEDSETS, INDUCE-BARE-REP | 7 (204) | ex1 6, ls 1 | S-M |
| 9 | T-RATARITH: register RationalArith, rational Le/Lt/Min/Max on the table engine | LIB-RATIONALARITH | 4 (208) | ls 4 | M |
| 10 | T-STATS: Statistics library + CheckStatistic engine | LIB-STATISTICS, STAT-NOIMPL | 26 (234) | ls 9, wx 17 | L |
| 11 | T-FOR-NONSYM: For over infinite carriers (parametric families) | FOR-NONSYM | 16 (250) | ls 14, wx 2 | L |

T-RATARITH comes 9th on rows alone, but it gates all of ls and wx. If doc 05/06 coverage is the priority, do 9 ->
10 -> 11 as one track after task 1. The remaining 3 rows are downstream only: they lift when their premise does.

## Findings for the documents

- ls LiveArbitration `(CheckSafety NormFirst ... (Via StutterNormFirst))`: in the probe, the Via simulation targets
  a different machine. This looks like a document error. It will come back as InvalidInput once the earlier causes
  are fixed.
- RationalArith, Statistics, BoundedSets and Parallel are marked PROPOSED in the documents. They are missing from
  both `registry_gen.c` and `registry_beyond_gen.c` and from `M4_LIBS`, so `--beyond-release` refuses them too.
- The mg modules use the short form `(Profile Crisp)`, so they cannot reach the symbolic-only requests. Switching
  them to `(Carriers Symbolic)` makes things worse (89 of 92 Unsupported), because their Enums are not 0..n-1 with a
  power-of-two size.

## Probes run (survey-only copies under work/tmp/wxs/probe, not committed)

ex1_crisp, ex1_noif, ex1_noif_ctr, ex3_cases, mg_sym, mg_tick, ls_nat, ls_nat_st, ls_nat_st2, wx_nat, wx_nat_st.
Each probe's edit and outcome is in `cause_notes.md` (working notes, in order). The ones that decided something:
- mg_tick: removing a single map call answers 7 of the 9 OpenItems rows, which confirms MAPCALL-CASES as their root.
- ex1_crisp: switching the profile to Crisp answers 6 of 61, which shows the profile alone is not enough.
- mg_sym: negative (89 of 92 Unsupported; see the findings above).

## Release mode only (38 rows)

Release mode refuses 38 more rows that `--beyond-release` answers: ex4 8, ls 7, mg 10, wx 13. All 38 are
release-manifest gates, not engine gaps. 31 come from `Profile Dynamics Stochastic is outside the first release`
and 7 from `library NatArith is outside the first release`. They are lifted by a manifest decision (which libraries
and profiles the first release takes), not by engineering work, so they are left out of the task order above.
