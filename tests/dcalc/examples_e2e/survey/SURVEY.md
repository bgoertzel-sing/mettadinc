# WX-SURVEY: why 253 worked-example requests come back Unsupported (t-2026-11-30-mettadinc-wx-survey)

## Summary

You asked me to classify every request in Ben's worked examples (docs 03-06) that dcalc answers `Unsupported`, find the cause chain behind each one, estimate the cost of fixing each cause, and propose a task order. This is a survey only, with no `src/` change. Base: main 210ebdf.

Counts. In beyond-release mode, 50 rows come back Checked, Refuted or Estimated and 1 Unknown (andy's 51), 2 are InvalidInput and 253 are Unsupported (ex1 61, ex2 9, ex3 32, ex4 28, ls 28, mg 75, wx 20). In release mode, 13 rows are answered (ex2 6, mg 7), 2 are InvalidInput and 291 are Unsupported. The 38 rows that are Unsupported only in release mode are manifest gates: Stochastic 31, NatArith 7.

Answer, revised after review 2. The 253 rows map to the cause ids in `cause_table.tsv`. They group into 13 ranked tasks covering 209 rows, plus a deferred bucket of 41 rows and 3 downstream-only rows (209 + 41 + 3 = 253). Two engine gaps dominate:
- T-MAPCALL, map calls inside bodies: 74 rows (mg 51, ex3 23).
- T-GRADED, Graded-profile logic, Div and NatArith heads: 47 more rows.

Together these reach 121 rows. All 121 are first-only chains: the engine reports only its first refusal and a later cause may remain, so 121 is an UPPER BOUND. Only 46 rows were probed past their first cause. Another 48 rows rest on suspected causes, taken from reading the source and the documents. They include the missing DecisionProcess handler (ex4 1-21) and the missing CheckInterpretation/Consumer handler (mg 70-77).

The order says andy approved admitting RationalArith, so RationalArith is ranked as T-RATARITH rather than deferred. It lifts ls 21-24 once T-MAPCALL is done. Only Statistics, Parallel and BoundedSets stay deferred: Statistics 37 rows, Parallel 3, Statistics+BoundedSets 1. Doc 05 marks these PROPOSED.

Open, needs a decision from Ben or andy:
1. Should Statistics be registered? That would unlock the deferred track.
2. Should DecisionProcess and CheckInterpretation be implemented, or stay Unsupported? DecisionProcess is PROPOSED, and CheckInterpretation has no spec section.
3. The per-task questions in the gates table, including whether a symbolic For and the Hyperseed Output form (ex1 7) are in scope.

Two ex2 Conditional rows could not be rerun because the CaDiCaL and cake_lpr binaries are missing on this host. One ls request (LiveArbitration CheckSafety, Via mismatch) looks like a document error.

## Base and method

- Base: `main` 210ebdf. The order allowed 210ebdf or newer, so I used that rather than the 1379bdd3 named in the
  hive record. `dcalc` was built from it. The regenerated tables matched the committed `out/` except for the 2 ex2
  Conditional rows (no proof backend on this host).
- `cause_table.tsv`: one line per beyond-mode Unsupported row (doc, idx, module, request, cause chain, first reason, chain_status = probed/first-only/suspected, deferred_libs).
- `classify.py`: the rules that map the engine reason, and probe results, to cause ids.
- `catalogue.py` (review 2): regenerates the Rows and Docs cells of the cause catalogue from `cause_table.tsv`.
- `order.py`: a greedy task order by rows whose *known* chain is covered (upper bound for first-only rows); deferred-library rows are listed separately.
- `run_probe.sh`: copies a bundle, applies one `sed` edit to the copy and reruns `dcalc --beyond-release`. Probes
  only expose the next cause. Answers from edited copies (e.g. RationalArith swapped for NatArith) are not valid
  answers. Review 1: all scripts now resolve paths relative to this directory (no host paths); `python3 classify.py` regenerates `cause_table.tsv` from the committed `unsupported_beyond.tsv` and `probes/*.out`, and `run_probe.sh` writes its scratch copy under `$PROBE_WORK` (default `./work`).

## Cause catalogue

Rows = beyond-mode Unsupported rows whose chain contains the cause (a row can count under several causes).
Cost: S = under a day, local change; M = 1-3 days, new evaluator path + tests; L = new engine/backend work.

| Cause | Rows | Docs | Where | Cost |
|---|---|---|---|---|
| C-LOGIC-GRADED: If/Eq/And/Or/Not in a Cases body lowered only in Crisp | 58 | ex1 | model.c:219 | S |
| C-DIV-CASES: Div only on the Contracts `(Body ($x) e)` path (eval_rat_body), not in Cases | 45 | ex1 | model.c:456/892 | S-M |
| C-LIB-RATIONALARITH: doc-PROPOSED library, not yet in registry or M4_LIBS; andy approved admitting it (order), so ranked as T-RATARITH, not deferred | 46 | ls wx | admit.c:1119 | S gate + M ops |
| C-MAPCALL-CASES: eval_body has no call to another (Cases/Table) map | 52 | ex3 mg | model.c:158 | M |
| C-FAMILY-PARTIAL: `(step calm)` / `(latest F)` partial application refused | 33 | ex4 mg | families.c:145 | M |
| C-PROFILE-SPLIT: `(Observe l m (Values ..))` Graded-only vs logic Crisp-only | 34 | ex1 | model.c:980 | S (with C-LOGIC-GRADED) |
| C-PORT-MAP-NOBODY: parameterised Cases map used as a port family | 25 | ls mg wx | families.c:72/229 | S-M |
| C-LIB-STATISTICS + C-STAT-NOIMPL: library unregistered, CheckStatistic has no handler | 38/25 | ls wx | registry only | L |
| C-SUBSET-BODY: Subset carrier predicate must be a Cases map | 31 | ex3 | model.c:300 | S (needs MAPCALL) |
| C-BODY-FAMILY-CALL: Body calling a parameterised map, e.g. `(decide floor ..)` | 21 | mg | ops_contracts.c:94 | M |
| C-FOR-NONSYM: `(For $v C)` with C infinite (Rational subset, Symbol All) | 16 | ls wx | families.c:207 | L |
| C-REQ-SYM-GATE: CheckBlockPartition only via `(Carriers Symbolic)` (review 2: CheckInterpretation rows moved to C-CHECKINTERP-NOHANDLER) | 7 | mg | ops_dispatch.c:48 | M-L |
| C-OP-POPCOUNT / C-OP-BITOR / C-TOL-MEET: ops absent from src/dcalc | 14/12/7 | ex1 | - | M |
| C-MAPCALL-BODY, C-LOGIC-BODY, C-NATARITH-TYPEFORM/-CASES, C-BOOL-ENCODE | 16/2/3/11/1 | mg | model.c type-form path | S each |
| C-MON-IMPORTED-CTX / C-MON-NONENUM-CTX / C-MON-SR | 5/2/1 | ex4 wx | ops monitors | S/S/M |
| C-TRANSFER-WITHIN / C-IMPORT-INLINER / C-REQ-NOT-IMPL (FindTransfers, TransportSkill) | 3/2/3 | ex3 | ops_transfers.c | S/S/M |
| C-LIB-PARALLEL / C-LIB-BOUNDEDSETS / C-INDUCE-BARE-REP | 3/1/3 | ex1 ls | admit.c:1119 | S/M/S |
| C-SYM-REQ-NOIMPL / -LIMITS / -REACH-MACHINE / -WIDE (M3 symbolic engine) | 3/3/2/1 | ex2 | ops_sym.c | M-L |
| C-DECISIONPROCESS-NOHANDLER / C-CHECKOPTIMAL-NOHANDLER / C-PULLBACK-NOHANDLER: no DecisionProcess, CheckOptimal or PullbackPolicy handler in src/dcalc (stoch.c is DecisionModel only) | 21/2/1 | ex4 | stoch.c | L |
| C-CHECKINTERP-NOHANDLER: CheckInterpretation/Consumer has no dispatch handler (ops_dispatch.c:44) | 8 | mg | ops_dispatch.c:44 | L |
| C-PARALLEL-NOHANDLER: no ParallelMachine handler (rows also need the deferred Parallel library) | 3 | ex1 | - | M |
| C-INDUCE-OUTPUT-HYPERSEED: InduceExact `(Output D Representation)` form evaluated only on a `(Use Hyperseed)` module (M7); Hyperseed-tied | 1 | ex1 | - | S-M |
| C-DOWNSTREAM: only a premise row is Unsupported | 3 | ex1 ex3 | - | none |

## Per-cause references, soundness risks and release-1 status (review 1 finding 3; updated for review 2)

Refs: L = docs/e0/docs/01_language_specification/mettadinc_language_spec.txt (section), W03/W04/W05 = worked-example
text files of docs 03/04/05 (line). Release 1 = spec §16.1 "first release" (graded deterministic core, table and
symbolic backend, CheckBlockPartition, GradedKernels; 45 manifest claims). "Core" = inside that core language but
not one of the 45 claims; "Later" = a later stage named in §16.1; "PROPOSED" = the document itself marks it PROPOSED.

| Cause | Spec / doc ref | Release 1? | Soundness risk if fixed carelessly |
|---|---|---|---|
| C-LOGIC-GRADED, C-PROFILE-SPLIT | L §4 graded core, §5.4 admitted pure fragment; W03 §3.5 | Core | treating a graded value as a Boolean guard; If/Eq must stay crisp-valued or the defect bound is wrong |
| C-DIV-CASES | L §2.9 numbers have types, §5.4 | Core | division by zero and non-exact (float) quotients; must stay rational |
| C-MAPCALL-CASES / -BODY | L §5.4 | Core | recursion/termination of map calls; admission must reject cycles |
| C-FAMILY-PARTIAL, C-BODY-FAMILY-CALL, C-PORT-MAP-NOBODY | L §5.2, §5.4 | Core | wrong binding of partially applied parameters; port totality |
| C-SUBSET-BODY | L §5.2; W03 l.1848, 1891 | Core | membership must be decidable; totality obligation on Subset states |
| C-NATARITH-*, C-BOOL-ENCODE | L §2.9 | Core (NatArith in M4_LIBS) | overflow/negative Nat semantics |
| C-REQ-SYM-GATE (CheckBlockPartition only; CheckInterpretation rows moved to C-CHECKINTERP-NOHANDLER in review 2) | L §16.1 names CheckBlockPartition | Release 1 | symbolic backend must answer Unsupported, never a wrong Checked |
| C-CHECKINTERP-NOHANDLER | W04 §3.5 Consumer registry (l.517) | PROPOSED | new request; custody/Accepts rules not specified in L |
| C-OP-POPCOUNT / -BITOR | W03 l.706, 710, 1173 (BitVectors) | Later (BitVectors in M4_LIBS) | width/slice semantics |
| C-TOL-MEET | L §3.2 tolerances; W03 l.717 | Core | meet of pullback tolerances must be the lattice meet, not a pointwise max |
| C-DECISIONPROCESS / CHECKOPTIMAL / PULLBACK-NOHANDLER | W03 l.2236, 2280 ("DecisionProcess: PROPOSED") | PROPOSED | stochastic reading: Estimated vs Checked status |
| C-LIB-PARALLEL, C-PARALLEL-NOHANDLER | W03 l.697; L §10 composition kernel | Later | synchronisation semantics of Copies |
| C-LIB-RATIONALARITH | W05 l.477, 1075 ("PROPOSED libraries"); order blocker list: andy approved admitting it | Later, approved (ranked as T-RATARITH) | exact rationals only: no float fallback in Le/Lt/Min/Max; registry and M4_LIBS must agree |
| C-LIB-STATISTICS, C-STAT-NOIMPL, C-FOR-NONSYM, C-LIB-BOUNDEDSETS | W05 l.1075, 1100, 1114 ("PROPOSED libraries") | PROPOSED (Statistics/BoundedSets deferred; FOR-NONSYM ranked) | estimand validity; For over an infinite carrier cannot be enumerated |
| C-INDUCE-OUTPUT-HYPERSEED | engine reason for ex1 7 (M7 Hyperseed gate) | Later (M7, Hyperseed-tied) | evaluating the Output form outside a Hyperseed module without its context |
| C-MON-*, C-TRANSFER-*, C-IMPORT-INLINER, C-SYM-* | L §7, §8, Table 7; monitors/transfers code | Later | estimated vs exact status; transport rules of Table 7 |

## Proposed task order (regenerated after review 2)

The ranking is greedy. At each step it picks the task that brings the most rows to a state where every cause in the
row's *known* chain is covered (`order.py`, saved in `order_out.txt`). "Lifted" means the engine gets past every known
cause. It does not promise a Checked answer.

Chain status (column `chain_status` in `cause_table.tsv`): the engine stops at its first refusal, so most chains are incomplete.
- probed (46 rows): a probe removed the first cause and showed what comes next.
- first-only (159 rows): only the first refusal is known. A later cause may remain, so these "+Rows" are an UPPER BOUND.
- suspected (48 rows): later causes come from reading the source or the documents. No probe confirmed them.

Review 2, finding 1: the order says andy approved admitting RationalArith, so RationalArith is no longer deferred.
T-RATARITH (registry + `M4_LIBS` + rational Le/Lt/Min/Max on the table engine) is ranked. Only Statistics, Parallel
and BoundedSets stay deferred: 41 rows (Statistics 37, Parallel 3, Statistics+BoundedSets 1), not ranked.

| # | Task | +Rows (cum) | Chain status of those rows | Rows lifted | Cost |
|---|---|---|---|---|---|
| 1 | T-MAPCALL: map calls in bodies (plain, parameterised, partial, port families, Subset predicates) | 74 (74) | first-only 74 | mg 51, ex3 23 | M |
| 2 | T-GRADED: If/Eq/And + Div + NatArith heads in Graded Cases / type-form / Body maps | 47 (121) | first-only 47 | ex1, mg | M |
| 3 | T-DPROC: DecisionProcess handler, CheckOptimal, PullbackPolicy (doc 03 marks it PROPOSED) | 21 (142) | suspected 21 | ex4 1-21 | L |
| 4 | T-BITOPS: PopCount, BitOr, Meet tolerance | 14 (156) | first-only 14 | ex1 48-61 | M |
| 5 | T-SYM: M3 symbolic requests/limits | 9 (165) | first-only 9 | ex2 | M-L |
| 6 | T-MON: imported / non-Enum monitor contexts, ShiryaevRoberts | 8 (173) | first-only 8 | ex4, wx | S-M |
| 7 | T-TRANSFER: (Within d), import inliner, FindTransfers/TransportSkill | 8 (181) | suspected 8 | ex3 | S-M |
| 8 | T-CHECKINTERP: CheckInterpretation/Consumer handler (new feature) | 8 (189) | suspected 8 | mg 70-77 | L |
| 9 | T-TABLE-SYMREQ: CheckBlockPartition on the table engine | 7 (196) | suspected 4, first-only 3 | mg | M-L |
| 10 | T-RATARITH: admit RationalArith (andy approved) | 4 (200) | probed 4 | ls 21-24 (after T-MAPCALL) | S-M |
| 11 | T-FOR-NONSYM: `(For $v C)` over infinite carriers | 5 (205) | probed 5 | ls 26-30 (after T-RATARITH) | L |
| 12 | T-SMALL: InduceApprox on a bare Representation | 3 (208) | suspected 3 | ex1 39-41 (after T-GRADED) | S |
| 13 | T-HYPERSEED: InduceExact `(Output D Representation)` outside a `(Use Hyperseed)` module (M7); Hyperseed-tied | 1 (209) | first-only 1 | ex1 7 | S-M |

209 ranked + 41 deferred + 3 downstream-only (they lift with their premise) = 253.
Deferred, not ranked (41 rows): T-STATS (Statistics library + CheckStatistic; 37 of these rows also need RationalArith),
the Parallel library + ParallelMachine handler (ex1 45-47), BoundedSets (1 ls row). These need a design decision first.

ReceiptLedger (review 2, finding 5): ex1 48-61 now carry per-row chains from reading belief_memory.metta l.201-300,
not from probes: every row needs PopCount (the `counts` map), Graded logic and Div; rows on Ledger also need BitOr
(its `merge union`); only the 7 Implementation rows need the Meet tolerance. The per-op counts (14/12/7) are a module
reading, not probe evidence. The ranking is unaffected because T-BITOPS bundles all three ops.

## Per-task gates, mutants and open questions (review 1 finding 3; updated for review 2)

Each task keeps the house gate: build, `run_e2e.py` release + beyond tables regenerated, the conformance suite
(45 release-1 claims Checked, the other 78 still Unsupported in release mode), and a known-answer canary row.
"Mutant" = a deliberate wrong change the new tests must catch.

| Task | Rows (status) | Gate (must hold before merge) | Mutants the tests must kill | Question for andy / Ben |
|---|---|---|---|---|
| T-MAPCALL | 74 (first-only: upper bound) | mg OpenItems probe rows answer as the probe did; a cyclic map call is refused at admission | drop the callee argument; call the wrong arm of a Cases map; accept a recursive cycle | Are map calls in Cases bodies part of the §5.4 admitted pure fragment, or a later extension? |
| T-GRADED | 47 (first-only) | ex1 rows 23-30 answer; Crisp results unchanged byte-for-byte | If treats a graded value >0 as true; Div rounds to float; Eq compares unnormalised rationals | Should If/Eq on a Graded profile be refused (crisp-only guard) or lowered with a defect? |
| T-DPROC | 21 (suspected) | ex4 1-21 answer with the statuses doc 03 §6 states; DecisionModel results unchanged | CheckOptimal reports Checked for an Estimated policy; Pullback drops an action | DecisionProcess is marked PROPOSED (W03 l.2280): implement now or keep Unsupported? |
| T-BITOPS | 14 (first-only) | ex1 48-61 (ReceiptLedger) answer; per-op need from module reading: PopCount 14, BitOr 12, Meet 7; BitVectors fixtures unchanged | PopCount off-by-one on the slice end; BitOr as XOR; Meet as join | none |
| T-SYM | 9 (first-only) | ex2 rows; symbolic never returns Checked where the table engine says Refuted | widen limit silently; skip a reachability obligation | none |
| T-MON | 8 (first-only) | monitor fixtures unchanged; imported context resolved by name | wrong context binding; SR threshold off by one | none |
| T-TRANSFER | 8 (suspected; needs T-MAPCALL first) | ex3 transfer rows; Table 7 transport rules checked | transfer across mismatched frames accepted | Is FindTransfers/TransportSkill in scope before the composition kernel? |
| T-TABLE-SYMREQ | 7 (4 suspected, 3 first-only) | CheckBlockPartition answers on the table engine and agrees with the symbolic one where both run | partition check ignores one block | none |
| T-CHECKINTERP | 8 (suspected; new feature) | mg 70-77, only after the consumer machines themselves answer | Accepts check ignores custody | CheckInterpretation/Consumer has no spec section in L: who writes the semantics? |
| T-SMALL | 3 (suspected; after T-GRADED) | ex1 39-41 (InduceApprox on a bare Representation) answer; InduceApprox on a declared Representation unchanged | accept a bare name that is not a Representation; use the wrong carrier for the induced map | none |
| T-RATARITH | 4 (probed; after T-MAPCALL) | ls 21-24 answer; RationalArith added to registry and `M4_LIBS` together; release-mode manifest unchanged | rational Le/Lt compared as floats; Min/Max on unnormalised rationals | none (andy approved admitting it) |
| T-FOR-NONSYM | 5 (probed; after T-RATARITH) | ls 26-30 answer or are refused with a precise reason; finite For unchanged | enumerate a truncated prefix of an infinite carrier and report Checked | Is a symbolic For in scope for the next stage? |
| T-HYPERSEED | 1 (first-only) | ex1 7 answers inside a `(Use Hyperseed)` module context; non-Hyperseed modules still refused | evaluate the Output form without the Hyperseed context | Should the (Output D Representation) form be allowed outside Hyperseed modules (M7)? |

Deferred bucket (review 1 finding 4, revised by review 2 finding 1): 41 rows need a library outside `M4_LIBS`
(admit.c:1119) that is not approved, and are NOT ranked: Statistics 37 (these also need RationalArith), Parallel 3
(ex1 45-47, also need a ParallelMachine handler), Statistics+BoundedSets 1. Doc 05 marks these PROPOSED. They stay
Unsupported until a design decision registers the libraries. Question: does Ben want Statistics in the next stage at all?

## Findings for the documents

- ls LiveArbitration `(CheckSafety NormFirst ... (Via StutterNormFirst))`: in the probe, the Via simulation targets
  a different machine. This looks like a document error. It will come back as InvalidInput once the earlier causes
  are fixed.
- RationalArith, Statistics, BoundedSets and Parallel are marked PROPOSED in the documents (andy has since approved
  admitting RationalArith; see T-RATARITH). They are missing from
  both `registry_gen.c` and `registry_beyond_gen.c` and from `M4_LIBS`, so `--beyond-release` refuses them too.
- The mg modules use the short form `(Profile Crisp)`, so they cannot reach the symbolic-only requests. Switching
  them to `(Carriers Symbolic)` makes things worse (89 of 92 Unsupported), because their Enums are not 0..n-1 with a
  power-of-two size.

## Probes run (outputs committed in `probes/`; ex1_crisp*.out gzipped)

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
