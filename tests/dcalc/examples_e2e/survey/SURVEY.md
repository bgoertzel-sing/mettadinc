# WX-SURVEY: why 253 worked-example requests come back Unsupported (t-2026-11-30-mettadinc-wx-survey)

## Summary

Asked: classify every request in Ben's worked examples (docs 03-06) that dcalc answers `Unsupported`, find the
cause chain behind each, cost the causes and propose a task order. This is a survey only: no `src/` change.

Answer: 253 rows come back Unsupported in beyond-release mode (ex1 61, ex2 9, ex3 32, ex4 28, ls 28, mg 75, wx 20).
They map to the cause ids in `cause_table.tsv`, which group into 10 ranked tasks plus one deferred track. Two engine
gaps dominate. First, map calls inside bodies, task T-MAPCALL: 74 rows. Second, Graded-profile logic, Div and
NatArith heads, task T-GRADED: 48 more rows. Together they reach 122 rows. Those 122 rows are first-only chains: only
the engine's first refusal is known, so 122 is an UPPER BOUND. The engine stops at the first cause it hits, and only
46 rows were probed beyond it. 48 more rows rest on suspected causes taken from the source and the documents. Those
include the missing DecisionProcess handler (ex4 1-21), the missing CheckInterpretation/Consumer handler (mg 70-77)
and the missing ParallelMachine handler (ex1 45-47).

50 rows need a library outside `M4_LIBS`: RationalArith, Statistics, Parallel or BoundedSets. Doc 05 marks these
libraries PROPOSED. Those rows form a separate deferred bucket and are not ranked. They include all ls and wx
coverage. Release mode leaves 38 more rows Unsupported (ex4 8, ls 7, mg 10, wx 13).

Open, needs a decision from Ben or andy:
(1) whether to register RationalArith/Statistics, which would unlock the deferred track.
(2) whether to implement DecisionProcess and CheckInterpretation, both PROPOSED/unspecified in the spec, or keep them Unsupported.
(3) the per-task questions in the gates table.
Two ex2 Conditional rows could not be rerun because the CaDiCaL/cake_lpr binaries are missing on this host. One ls
request (LiveArbitration CheckSafety, Via mismatch) looks like a document error.

## Base and method

- Base: `main` 210ebdf. The order allowed 210ebdf or newer, so I used that rather than the 1379bdd3 named in the
  hive record. `dcalc` was built from it. The regenerated tables matched the committed `out/` except for the 2 ex2
  Conditional rows (no proof backend on this host).
- `cause_table.tsv`: one line per beyond-mode Unsupported row (doc, idx, module, request, cause chain, first reason, chain_status = probed/first-only/suspected, deferred_libs).
- `classify.py`: the rules that map the engine reason, and probe results, to cause ids.
- `order.py`: a greedy task order by rows whose *known* chain is covered (upper bound for first-only rows); deferred-library rows are listed separately.
- `run_probe.sh`: copies a bundle, applies one `sed` edit to the copy and reruns `dcalc --beyond-release`. Probes
  only expose the next cause. Answers from edited copies (e.g. RationalArith swapped for NatArith) are not valid
  answers. Review 1: all scripts now resolve paths relative to this directory (no host paths); `python3 classify.py` regenerates `cause_table.tsv` from the committed `unsupported_beyond.tsv` and `probes/*.out`, and `run_probe.sh` writes its scratch copy under `$PROBE_WORK` (default `./work`).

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

## Per-cause references, soundness risks and release-1 status (review 1, finding 3)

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
| C-REQ-SYM-GATE (CheckBlockPartition part) | L §16.1 names CheckBlockPartition | Release 1 | symbolic backend must answer Unsupported, never a wrong Checked |
| C-CHECKINTERP-NOHANDLER | W04 §3.5 Consumer registry (l.517) | PROPOSED | new request; custody/Accepts rules not specified in L |
| C-OP-POPCOUNT / -BITOR | W03 l.706, 710, 1173 (BitVectors) | Later (BitVectors in M4_LIBS) | width/slice semantics |
| C-TOL-MEET | L §3.2 tolerances; W03 l.717 | Core | meet of pullback tolerances must be the lattice meet, not a pointwise max |
| C-DECISIONPROCESS / CHECKOPTIMAL / PULLBACK-NOHANDLER | W03 l.2236, 2280 ("DecisionProcess: PROPOSED") | PROPOSED | stochastic reading: Estimated vs Checked status |
| C-LIB-PARALLEL, C-PARALLEL-NOHANDLER | W03 l.697; L §10 composition kernel | Later | synchronisation semantics of Copies |
| C-LIB-RATIONALARITH, C-LIB-STATISTICS, C-STAT-NOIMPL, C-FOR-NONSYM, C-LIB-BOUNDEDSETS | W05 l.477, 1075, 1100, 1114 ("PROPOSED libraries") | PROPOSED (deferred) | exact rationals only; estimand validity; For over an infinite carrier cannot be enumerated |
| C-MON-*, C-TRANSFER-*, C-IMPORT-INLINER, C-SYM-* | L §7, §8, Table 7; monitors/transfers code | Later | estimated vs exact status; transport rules of Table 7 |

## Proposed task order (regenerated after review 1)

The ranking is greedy. At each step it picks the task that brings the most rows to a fully lifted state, meaning
every cause in the row's known chain is covered (from `order.py`, saved in `order_out.txt`). "Lifted" means the
engine gets past every known cause. It does not promise a Checked answer.

Chain status (column `chain_status` in `cause_table.tsv`), from review 1, finding 1: the engine stops at the first
refusal, so most chains are incomplete.
- probed (46 rows): a probe removed the first cause and showed what comes next.
- first-only (159 rows): only the first refusal is known. A later cause may remain, so these "+Rows" are an UPPER BOUND.
- suspected (48 rows): the cause comes from reading the source or the documents (for example, no handler exists for
  DecisionProcess or CheckInterpretation). No probe confirmed it.

Deferred bucket (finding 4): 50 rows need a library outside `M4_LIBS` (admit.c:1119): RationalArith+Statistics 37,
RationalArith 9, Parallel 3, Statistics+BoundedSets 1. These rows are NOT ranked. They are listed below the table.

| # | Task | +Rows (cum) | Chain status of those rows | Docs | Cost |
|---|---|---|---|---|---|
| 1 | T-MAPCALL: map calls in bodies (plain, parameterised, partial, port families, Subset predicates) | 74 (74) | first-only 74 | mg, ex1, ex3 | M |
| 2 | T-GRADED: If/Eq/And + Div + NatArith heads in Graded Cases / type-form / Body maps | 48 (122) | first-only 48 | ex1, mg | M |
| 3 | T-DPROC: DecisionProcess handler, CheckOptimal, PullbackPolicy (new feature, PROPOSED in doc 03) | 21 (143) | suspected 21 | ex4 1-21 | L |
| 4 | T-BITOPS: PopCount, BitOr, Meet tolerance | 14 (157) | first-only 14 | ex1 | M |
| 5 | T-SYM: M3 symbolic requests/limits | 9 (166) | first-only 9 | ex2 | M-L |
| 6 | T-MON: imported / non-Enum monitor contexts, ShiryaevRoberts | 8 (174) | first-only 8 | ex4, wx | S-M |
| 7 | T-TRANSFER: (Within d), import inliner, FindTransfers/TransportSkill | 8 (182) | suspected 8 | ex3 | S-M |
| 8 | T-TABLE-SYMREQ: CheckBlockPartition / CheckInterpretation on the table engine | 7 (189) | suspected 4, first-only 3 | mg | M-L |
| 9 | T-CHECKINTERP: CheckInterpretation/Consumer handler (new feature) | 8 (197) | suspected 8 | mg 70-77 | L |
| 10 | T-SMALL: ParallelMachine handler, InduceApprox on a bare Representation (library part deferred) | 3 (200) | suspected 3 | ex1 45-47 | S-M |

Deferred, not ranked (50 rows): T-RATARITH (register RationalArith; rational Le/Lt/Min/Max on the table engine),
T-STATS (Statistics library + CheckStatistic), T-FOR-NONSYM (For over infinite carriers), the Parallel and
BoundedSets libraries. They cover all of ls (doc 05) and wx (doc 06). If doc 05/06 coverage becomes the priority,
these should run as one track once the libraries are registered. That needs a design decision first (see the questions).
The remaining 3 rows are downstream only: they lift when their premise does.

## Per-task gates, mutants and open questions (review 1, finding 3)

Each task keeps the house gate: build, `run_e2e.py` release + beyond tables regenerated, the conformance suite
(45 release-1 claims Checked, the other 78 still Unsupported in release mode), and a known-answer canary row.
"Mutant" = a deliberate wrong change the new tests must catch.

| Task | Rows (status) | Gate (must hold before merge) | Mutants the tests must kill | Question for andy / Ben |
|---|---|---|---|---|
| T-MAPCALL | 74 (first-only: upper bound) | mg OpenItems probe rows answer as the probe did; a cyclic map call is refused at admission | drop the callee argument; call the wrong arm of a Cases map; accept a recursive cycle | Are map calls in Cases bodies part of the §5.4 admitted pure fragment, or a later extension? |
| T-GRADED | 48 (first-only) | ex1 rows 23-30 answer; Crisp results unchanged byte-for-byte | If treats a graded value >0 as true; Div rounds to float; Eq compares unnormalised rationals | Should If/Eq on a Graded profile be refused (crisp-only guard) or lowered with a defect? |
| T-DPROC | 21 (suspected) | ex4 1-21 answer with the statuses doc 03 §6 states; DecisionModel results unchanged | CheckOptimal reports Checked for an Estimated policy; Pullback drops an action | DecisionProcess is marked PROPOSED (W03 l.2280): implement now or keep Unsupported? |
| T-BITOPS | 14 (first-only) | ex1 ReceiptLedger rows answer; BitVectors fixtures unchanged | PopCount off-by-one on the slice end; BitOr as XOR; Meet as join | none |
| T-SYM | 9 (first-only) | ex2 rows; symbolic never returns Checked where the table engine says Refuted | widen limit silently; skip a reachability obligation | none |
| T-MON | 8 (first-only) | monitor fixtures unchanged; imported context resolved by name | wrong context binding; SR threshold off by one | none |
| T-TRANSFER | 8 (suspected; needs T-MAPCALL first) | ex3 transfer rows; Table 7 transport rules checked | transfer across mismatched frames accepted | Is FindTransfers/TransportSkill in scope before the composition kernel? |
| T-TABLE-SYMREQ | 7 (4 suspected, 3 first-only) | CheckBlockPartition answers on the table engine and agrees with the symbolic one where both run | partition check ignores one block | none |
| T-CHECKINTERP | 8 (suspected; new feature) | mg 70-77, only after the consumer machines themselves answer | Accepts check ignores custody | CheckInterpretation/Consumer has no spec section in L: who writes the semantics? |
| T-SMALL | 3 (suspected) | ex1 45-47 still need Graded chain + ParallelMachine handler | Copies synchronised in the wrong order | Parallel is a later stage: keep deferred? |

Deferred bucket (finding 4): 50 rows need a library outside `M4_LIBS` (admit.c:1119) and are NOT ranked:
RationalArith+Statistics 37, RationalArith 9, Parallel 3, Statistics+BoundedSets 1. Docs 05 mark these PROPOSED.
They stay Unsupported until a design decision registers the libraries; nothing is costed against them beyond the
estimate in the cause table. Question: does Ben want RationalArith/Statistics in the next stage at all?

## Findings for the documents

- ls LiveArbitration `(CheckSafety NormFirst ... (Via StutterNormFirst))`: in the probe, the Via simulation targets
  a different machine. This looks like a document error. It will come back as InvalidInput once the earlier causes
  are fixed.
- RationalArith, Statistics, BoundedSets and Parallel are marked PROPOSED in the documents. They are missing from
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
