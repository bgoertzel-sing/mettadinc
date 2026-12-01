# WX-SURVEY: why 253 worked-example requests come back Unsupported (t-2026-11-30-mettadinc-wx-survey)

## Summary

You asked me to classify every request in Ben's worked examples (docs 03-06) that dcalc answers `Unsupported`, find the cause chain behind each one, estimate the cost of fixing each cause, and propose a task order. This is a survey only, with no `src/` change. Base: main 210ebdf.

Counts. In beyond-release mode, 50 rows come back Checked, Refuted or Estimated and 1 Unknown (andy's 51), 2 are InvalidInput and 253 are Unsupported (ex1 61, ex2 9, ex3 32, ex4 28, ls 28, mg 75, wx 20). In release mode, 13 rows are answered (ex2 6, mg 7), 2 are InvalidInput and 291 are Unsupported. The 38 rows that are Unsupported only in release mode are manifest gates: Stochastic 31, NatArith 7.

Answer, revised after review 4. The 253 rows map to the cause ids in `cause_table.tsv`. They group into 13 tasks in 12 ranked steps covering 208 rows (T-DPROC and T-LAWMAP are ranked together as one pair, since ex4 1-21 need both). The rest are 1 missing-artifact row (ex1 7 needs the Hyperseed registry, so it stays Unsupported), a deferred bucket of 41 rows and 3 downstream-only rows (208 + 1 + 41 + 3 = 253). The order is now ranked by rows per unit of work (S=1, S-M=1.5, M=2, M-L=3, L=4); see "Proposed task order". Two engine gaps dominate:
- T-MAPCALL, map calls inside bodies: 74 rows (mg 51, ex3 23).
- T-GRADED, Graded-profile logic, Div and NatArith heads: 47 more rows.

Together these reach 121 rows. That is an UPPER BOUND: 112 of the 121 rows are first-only or suspected chains, so a later cause may remain. Across all 253 rows: 48 probed, 7 probe-answered, 68 first-only (one known cause) and 130 suspected (causes after the first come from reading).

Review 3 corrections. The 14 ReceiptLedger rows (ex1 48-61) are stopped first by their `(BitVector 6) (All)` carrier, which is not a table carrier. A committed canary shows this. T-BITOPS is replaced by T-BVTABLE, the whole BitVectors fragment on the table engine, at cost L. The earlier "document error" claim was wrong and is withdrawn: the ls InvalidInput row is an intended negative fixture.

The order says andy approved admitting RationalArith, so RationalArith is ranked as T-RATARITH rather than deferred. It lifts ls 21-24 once T-MAPCALL is done. Only Statistics, Parallel and BoundedSets stay deferred: Statistics 37 rows, Parallel 3, Statistics+BoundedSets 1. Doc 05 marks these PROPOSED.

Open, needs a decision from Ben or andy:
1. Should Statistics be registered? That would unlock the deferred track.
2. Should DecisionProcess and CheckInterpretation be implemented, or stay Unsupported? DecisionProcess is PROPOSED, and CheckInterpretation has no spec section.
3. Should the table engine enumerate BitVector carriers (T-BVTABLE), or should ReceiptLedger stay on the symbolic engine?
4. The per-task questions in the gates table, including whether a symbolic For is in scope.

Two ex2 Conditional rows could not be rerun because the CaDiCaL and cake_lpr binaries are missing on this host. The one ls InvalidInput row, ls 25 (CheckSafety NormFirst via StutterWeighted; outside the 253), is an intended negative fixture, not a document error.

## Base and method

- Base: `main` 210ebdf. The order allowed 210ebdf or newer, so I used that rather than the 1379bdd3 named in the
  hive record. `dcalc` was built from it. The regenerated tables matched the committed `out/` except for the 2 ex2
  Conditional rows (no proof backend on this host).
- `cause_table.tsv`: one line per beyond-mode Unsupported row (doc, idx, module, request, cause chain, first reason, chain_status = probed/probe-answered/first-only/suspected, deferred_libs).
- `classify.py`: the rules that map the engine reason, and probe results, to cause ids.
- `catalogue.py` (review 2): regenerates the Rows and Docs cells of the cause catalogue from `cause_table.tsv`.
- `order.py`: the task order, greedy by rows per unit of work, with the raw-row order and rows unlocked by each task alone for comparison; deferred-library and missing-artifact rows are listed separately. `canary/`: the BitVector-carrier canary (review 3). `probes/probes.sh`: the exact probe commands (review 3).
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
| C-BV-TABLE: `(BitVector n) (All)` is not a table carrier (model.c:402 admit_carrier refuses non-Enum/Product carriers; the Representation over it is then skipped, ops_req.c:43-44); SetBit/Slice only in ops_sym.c, BitAnd nowhere; first cause of every ReceiptLedger row (review 3) | 14 | ex1 | model.c:423 | L |
| C-OP-POPCOUNT / C-OP-BITOR / C-TOL-MEET: ops absent from src/dcalc; behind C-BV-TABLE, counts from reading | 14/12/7 | ex1 | - | M |
| C-MAPCALL-BODY, C-LOGIC-BODY, C-NATARITH-TYPEFORM/-CASES, C-BOOL-ENCODE | 16/2/3/11/1 | mg | model.c type-form path | S each |
| C-MON-IMPORTED-CTX / C-MON-NONENUM-CTX / C-MON-SR | 5/2/1 | ex4 wx | ops monitors | S/S/M |
| C-TRANSFER-WITHIN / C-IMPORT-INLINER / C-REQ-NOT-IMPL (FindTransfers, TransportSkill) | 3/2/3 | ex3 | ops_transfers.c | S/S/M |
| C-LIB-PARALLEL / C-LIB-BOUNDEDSETS / C-INDUCE-BARE-REP | 3/1/3 | ex1 ls | admit.c:1119 | S/M/S |
| C-SYM-REQ-NOIMPL / -LIMITS / -REACH-MACHINE / -WIDE (M3 symbolic engine) | 3/3/2/1 | ex2 | ops_sym.c | M-L |
| C-DECISIONPROCESS-NOHANDLER / C-CHECKOPTIMAL-NOHANDLER / C-PULLBACK-NOHANDLER: no DecisionProcess, CheckOptimal or PullbackPolicy handler in src/dcalc (stoch.c is DecisionModel only) | 21/2/1 | ex4 | stoch.c | L |
| C-LAW-MAPCALL: a map call, or a non-closed head such as Families Switch, inside a law term is outside the Laws fragment (stoch.c:804 and 808; repo fixture tests/dcalc/laws/fixtures/laws_mapcall.metta); the ex4 kernels and reward laws call fills/after/held/edge/step inside Coin/Image/Indep (market_maker.metta l.58-76, l.141-145); review 4, finding 1 | 21 | ex4 | stoch.c:756-808 | M-L |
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
| C-BV-TABLE (review 3, finding 1) | belief_memory.metta l.205 `(BitVector 6) (All)`, l.210-254 SetBit/Slice/BitAnd; model.c:402, ops_req.c:43-44 | Later (BitVectors fragment on the table engine) | enumerating 2^n states silently truncated; bit ops with the wrong width or bit order |
| C-LAW-MAPCALL (review 4, finding 1) | stoch.c:756-808 (reasons at l.804, 808); fixture tests/dcalc/laws/fixtures/laws_mapcall.metta; market_maker.metta l.58-76, l.141-145 | Later (Laws fragment widening) | a map call in a law leaf must be total and terminating on its carrier; Families Switch must dispatch on the same argument as outside the law |
| C-MON-*, C-TRANSFER-*, C-IMPORT-INLINER, C-SYM-* | L §7, §8, Table 7; monitors/transfers code | Later | estimated vs exact status; transport rules of Table 7 |

## Proposed task order (regenerated after review 3)

`order.py` (output saved in `order_out.txt`) counts a row as "lifted" when every cause in its *known* chain is covered.
That means the engine gets past every known cause. It does not promise a Checked answer.

Review 3, finding 3: the PRIMARY order now ranks by rows per unit of work. At each step a greedy pass picks the task
with the most newly lifted rows divided by cost, using S=1, S-M=1.5, M=2, M-L=3, L=4. The old raw-row order is still
printed in `order_out.txt` for comparison. In the review-2 order T-DPROC was #3; ranked per unit of work it dropped to #5 in review 3.
The comparison order printed now takes single tasks only, so T-LAWMAP (#12, 0 rows) and T-DPROC (#13, 21 rows) come last there.
Review 4, finding 1: ex4 1-21 need T-DPROC AND T-LAWMAP (a new cause, C-LAW-MAPCALL). Neither lifts a row alone, so
order.py now also considers a pair of tasks whose joint gain exceeds the sum of their single gains, costed as the sum of
both (L + M-L = 7 units). The pair drops from #5 (T-DPROC alone, 5.2 rows/unit) to #8 (3.0 rows/unit).
Task lumping: T-MAPCALL bundles six causes (model.c:158/300, families.c:72/145/229, ops_contracts.c:94) into one M task.
Rows per unit depends on that choice: split into smaller tasks, each piece lifts fewer rows alone. The top two stay first
only if the pieces keep a similar cost per row; I did not recompute a split order, so the exact ratios of 37.0 and
23.5, and the ranks of the two lumped tasks, depend on this choice.

Chain status (column `chain_status` in `cause_table.tsv`; review 3, finding 6 redefines the labels):
- probed (48 rows): a probe removed the first cause and showed the next one, or the probe still refused the row.
- probe-answered (7 rows): mg OpenItems rows that the mg_tick probe answered (Checked or Refuted).
- first-only (68 rows): the chain has exactly one known cause, the engine's first refusal. A later cause may remain.
- suspected (130 rows): the chain has more than one cause, and the causes after the first come from reading the module
  or the source, not from a probe.
For first-only and suspected rows, the "+Rows" counts are an UPPER BOUND.

| # | Task | Cost | +Rows (cum) | Rows/unit | Alone | Rows lifted |
|---|---|---|---|---|---|---|
| 1 | T-MAPCALL: map calls in bodies (plain, parameterised, partial, port families, Subset predicates) | M | 74 (74) | 37.0 | 74 | mg 51, ex3 23 |
| 2 | T-GRADED: If/Eq/And + Div + NatArith heads in Graded Cases / type-form / Body maps | M | 47 (121) | 23.5 | 45 | ex1 38, mg 9 |
| 3 | T-MON: imported / non-Enum monitor contexts, ShiryaevRoberts | S-M | 8 (129) | 5.3 | 8 | ex4 7, wx 1 |
| 4 | T-TRANSFER: (Within d), import inliner, FindTransfers/TransportSkill | S-M | 8 (137) | 5.3 | 0 | ex3 |
| 5 | T-BVTABLE: the BitVectors fragment on the table engine (carrier enumeration, SetBit/Slice/BitAnd, PopCount/BitOr, Meet) | L | 14 (151) | 3.5 | 0 | ex1 48-61 |
| 6 | T-SMALL: InduceApprox on a bare Representation | S | 3 (154) | 3.0 | 0 | ex1 39-41 (after T-GRADED) |
| 7 | T-SYM: M3 symbolic requests/limits | M-L | 9 (163) | 3.0 | 9 | ex2 |
| 8 | T-DPROC + T-LAWMAP, costed jointly: DecisionProcess handler, CheckOptimal, PullbackPolicy (PROPOSED in doc 03; needs a decision) AND map calls / Families Switch inside law terms (stoch.c:804, 808) | L + M-L | 21 (184) | 3.0 | 0 + 0 | ex4 1-21 (need both) |
| 9 | T-RATARITH: admit RationalArith (andy approved) | S-M | 4 (188) | 2.7 | 0 | ls 21-24 (after T-MAPCALL) |
| 10 | T-TABLE-SYMREQ: CheckBlockPartition on the table engine | M-L | 7 (195) | 2.3 | 3 | mg |
| 11 | T-CHECKINTERP: CheckInterpretation/Consumer handler (new feature) | L | 8 (203) | 2.0 | 0 | mg 70-77 |
| 12 | T-FOR-NONSYM: `(For $v C)` over infinite carriers | L | 5 (208) | 1.2 | 0 | ls 26-30 (after T-RATARITH) |

"Alone" is the number of rows a task lifts by itself, with every other cause still present. Eight tasks lift 0 rows alone:
T-TRANSFER, T-BVTABLE, T-SMALL, T-RATARITH, T-FOR-NONSYM, T-CHECKINTERP, T-DPROC and T-LAWMAP each have rows that also need
an earlier task (mostly T-MAPCALL or T-GRADED). That is why they sit behind those two tasks.

208 ranked + 1 missing-artifact + 41 deferred + 3 downstream-only (they lift with their premise) = 253.
Deferred, not ranked (41 rows): T-STATS (Statistics library + CheckStatistic; 37 of these rows also need RationalArith),
the Parallel library + ParallelMachine handler (ex1 45-47), BoundedSets (1 ls row). These need a design decision first.

### Rows that need a missing artifact (review 3, finding 4)

The order asked me to mark rows that need OmegaPLN, MeTTaProN, the omegaPLN adapter or the Hyperseed registry; those
rows stay Unsupported and are not ranked. Only one row is in this bucket: ex1 7, InduceExact `(Output D Representation)`,
which the engine evaluates only on a `(Use Hyperseed)` module and so needs the Hyperseed registry (M7). It was ranked as
T-HYPERSEED in review 2; it is now marked and not ranked. No beyond-mode Unsupported row names OmegaPLN, MeTTaProN or
the omegaPLN adapter in its request, its reason or its module's `Use` lines (grep over the documents and `cause_table.tsv`).

### ReceiptLedger (review 3, finding 1)

Review 2 read belief_memory.metta l.201-300 and missed the cause that actually stops these 14 rows. The state carrier is
`(BitVector 6) (All)` (l.205), and the maps use SetBit, Slice and BitAnd. model.c:402 (admit_carrier) does not treat a BitVector carrier
as a table carrier; SetBit and Slice exist only in ops_sym.c, and BitAnd exists nowhere. The committed canary
`canary/run_canary.sh` confirms it. The same identity map gets Unsupported "Representation Rid is outside the M0
fragment" on `(BitVector 2) (All)` and gets Checked on an Enum carrier (`canary/canary.out`). C-BV-TABLE now heads
every ReceiptLedger chain. The task is T-BVTABLE (cost L): the whole BitVectors fragment on the table engine, including
carrier enumeration. PopCount, BitOr and Meet are part of that task. The per-op counts (PopCount 14, BitOr 12, Meet 7)
come from reading the module, not from a probe.

## Per-task gates, mutants and open questions (review 1 finding 3; updated for reviews 2 and 3)

Each task keeps the house gate: build, `run_e2e.py` release + beyond tables regenerated, the conformance suite
(45 release-1 claims Checked, the other 78 still Unsupported in release mode), and a known-answer canary row.
"Mutant" = a deliberate wrong change the new tests must catch.

| Task | Rows (status) | Gate (must hold before merge) | Mutants the tests must kill | Question for andy / Ben |
|---|---|---|---|---|
| T-MAPCALL | 74 (35 suspected, 30 first-only, 2 probed, 7 probe-answered; upper bound) | mg OpenItems probe rows answer as the probe did; a cyclic map call is refused at admission | drop the callee argument; call the wrong arm of a Cases map; accept a recursive cycle | Are map calls in Cases bodies part of the §5.4 admitted pure fragment, or a later extension? |
| T-GRADED | 47 (33 suspected, 14 first-only) | ex1 rows 23-30 answer; Crisp results unchanged byte-for-byte | If treats a graded value >0 as true; Div rounds to float; Eq compares unnormalised rationals | Should If/Eq on a Graded profile be refused (crisp-only guard) or lowered with a defect? |
| T-DPROC (with T-LAWMAP) | 21 (suspected; need both) | together with T-LAWMAP, ex4 1-21 answer with the statuses doc 03 §6 states (T-DPROC alone lifts 0 rows); DecisionModel results unchanged | CheckOptimal reports Checked for an Estimated policy; Pullback drops an action | DecisionProcess is marked PROPOSED (W03 l.2280): implement now or keep Unsupported? |
| T-LAWMAP | 0 alone, 21 with T-DPROC | tests/dcalc/laws/fixtures/laws_mapcall.metta Qcoin/Qimage/Qindep/Qbody stop refusing "a map call inside a law term"; existing Laws fixtures unchanged | a law whose leaf calls a map is evaluated with the wrong argument binding, or Families Switch is mis-dispatched inside Coin/Image/Indep | admit map calls in law leaves only when the map is total on a finite carrier, or more widely? |
| T-BVTABLE | 14 (suspected; cost L) | ex1 48-61 (ReceiptLedger) answer; `canary/run_canary.sh` BitVector row turns Checked; BitVector carriers enumerate on the table engine; SetBit/Slice/BitAnd/PopCount/BitOr/Meet implemented there; BitVectors fixtures unchanged | enumerate fewer than 2^n states; SetBit on the wrong index; BitAnd as BitOr; PopCount off-by-one on the slice end; Meet as join | none |
| T-SYM | 9 (first-only) | ex2 rows; symbolic never returns Checked where the table engine says Refuted | widen limit silently; skip a reachability obligation | none |
| T-MON | 8 (first-only) | monitor fixtures unchanged; imported context resolved by name | wrong context binding; SR threshold off by one | none |
| T-TRANSFER | 8 (suspected; needs T-MAPCALL first) | ex3 transfer rows; Table 7 transport rules checked | transfer across mismatched frames accepted | Is FindTransfers/TransportSkill in scope before the composition kernel? |
| T-TABLE-SYMREQ | 7 (4 suspected, 3 first-only) | CheckBlockPartition answers on the table engine and agrees with the symbolic one where both run | partition check ignores one block | none |
| T-CHECKINTERP | 8 (suspected; new feature) | mg 70-77, only after the consumer machines themselves answer | Accepts check ignores custody | CheckInterpretation/Consumer has no spec section in L: who writes the semantics? |
| T-SMALL | 3 (suspected; after T-GRADED) | ex1 39-41 (InduceApprox on a bare Representation) answer; InduceApprox on a declared Representation unchanged | accept a bare name that is not a Representation; use the wrong carrier for the induced map | none |
| T-RATARITH | 4 (probed; after T-MAPCALL) | ls 21-24 answer; RationalArith added to registry and `M4_LIBS` together; release-mode manifest unchanged | rational Le/Lt compared as floats; Min/Max on unnormalised rationals | none (andy approved admitting it) |
| T-FOR-NONSYM | 5 (probed; after T-RATARITH) | ls 26-30 answer or are refused with a precise reason; finite For unchanged | enumerate a truncated prefix of an infinite carrier and report Checked | Is a symbolic For in scope for the next stage? |

Deferred bucket (review 1 finding 4, revised by review 2 finding 1): 41 rows need a library outside `M4_LIBS`
(admit.c:1119) that is not approved, and are NOT ranked: Statistics 37 (these also need RationalArith), Parallel 3
(ex1 45-47, also need a ParallelMachine handler), Statistics+BoundedSets 1. Doc 05 marks these PROPOSED. They stay
Unsupported until a design decision registers the libraries. Question: does Ben want Statistics in the next stage at all?

## Findings for the documents

- No document error found (review 3, finding 2 corrects review 2). The ls LiveArbitration request
  `(CheckSafety NormFirst ... (Via StutterWeighted))` is answered InvalidInput, and that is intended:
  live_memory.metta:352-355 labels it a negative fixture (StutterWeighted relates RealWeighted to Weighted), and the e2e
  README lists it as an intended fixture. The `(Via StutterNormFirst)` request is Unsupported with the port-map cause
  (C-PORT-MAP-NOBODY), like the other LiveArbitration rows.
- RationalArith, Statistics, BoundedSets and Parallel are marked PROPOSED in the documents (andy has since approved
  admitting RationalArith; see T-RATARITH). They are missing from
  both `registry_gen.c` and `registry_beyond_gen.c` and from `M4_LIBS`, so `--beyond-release` refuses them too.
- The mg modules use the short form `(Profile Crisp)`, so they cannot reach the symbolic-only requests. Switching
  them to `(Carriers Symbolic)` makes things worse (89 of 92 Unsupported), because their Enums are not 0..n-1 with a
  power-of-two size.

## Probes run (outputs committed in `probes/`; ex1_crisp*.out gzipped)

ex1_crisp, ex1_crisp_noobs, ex1_noif, ex1_noif_ctr, ex3_cases, mg_sym, mg_tick, ls_nat, ls_nat_st, ls_nat_st2, ls_norat,
wx_nat, wx_nat_st. Review 3, finding 7: the exact edit for each probe is now a command in `probes/probes.sh`
(`sh probes/probes.sh [name ...]`, which calls `run_probe.sh`). `run_probe.sh` appends a final `rc=<exit code>` line;
outputs committed before review 3 lack it, and that line is the only expected difference.
Rerun check (review 3): ex1_crisp, mg_sym, mg_tick, ls_nat, ls_nat_st, ls_nat_st2, ls_norat, wx_nat and wx_nat_st
reproduce byte for byte apart from that line. ex1_crisp_noobs matches on its first 12 results, but a full rerun hits the
300 s timeout on this host (rc=124). ex1_noif, ex1_noif_ctr and ex3_cases give the same status and reason counts but
different module digests, so their recorded edit is close to the original but not exact (noted in `probes.sh`).
Each probe's edit and outcome is in `cause_notes.md` (working notes, in order). The ones that decided something:
- mg_tick: removing a single map call answers 7 of the 9 OpenItems rows, which confirms MAPCALL-CASES as their root.
- ex1_crisp: switching the profile to Crisp answers 6 of 61, which shows the profile alone is not enough.
- mg_sym: negative (89 of 92 Unsupported; see the findings above).

## Release mode only (38 rows)

Release mode refuses 38 more rows that `--beyond-release` answers: ex4 8, ls 7, mg 10, wx 13. All 38 are
release-manifest gates, not engine gaps. 31 come from `Profile Dynamics Stochastic is outside the first release`
and 7 from `library NatArith is outside the first release`. They are lifted by a manifest decision (which libraries
and profiles the first release takes), not by engineering work, so they are left out of the task order above.
