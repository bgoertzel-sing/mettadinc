# WX-GRADED (T-GRADED v2): report

## Summary

The task was to let the checker answer worked-example rows whose stop was a Graded-profile condition (C-LOGIC-GRADED / C-DIV-CASES): Graded If/Le/Add/Quot and Div/Rat in map Bodies, with Sub allowed only under Graded, all in beyond mode only. Release output does not change (0 of 297 release outputs differ).

Result: of the 47 target rows, 16 are now answered (all in ex1 BeliefMemory) and 0 diverge from the documents. 7 match the document's status word, 7 give a value where the document gives no status word, and 2 have no stated status. The other 31 still stop, and each has a named cause: 18 ex1 GentleMemory rows stop at `Import BeliefMemory (Only ...)` (cross-module Import is not admitted and is not part of this order; the wx-survey classed these rows by their first, Graded stop and has no class for cross-module Import; see the section on why the 18 GentleMemory rows stop); 3 ex1 rows (6, 20, 21) use forms the document marks PROPOSED and return InvalidInput; ex1 row 13 leaves the 64-bit exact rational range; the 9 mg rows stop at non-Graded forms outside this order (type-form Cases operators outside M0 in days-left, Encode to Bool in nag-cap3, AbstractionMap ToDeadline, Representations Cap3 and AntiAsNag with no detail recorded, and the Machines DaysGoal, NagByDeadline and AntiNagGoal that depend on these). Open for the reviewer: whether Import support for GentleMemory (18 rows) should be the next task.

After review 1, two problems were fixed. The worked-example tables had gone stale and were regenerated; a new run-all gate, e2e_fresh, now fails whenever they drift from the binary. A Graded failure-value fixture (wg_fail) was added, along with 2 mutants that it kills. The row accounting above is unchanged. Details are in the Revision history at the end.

## 47-row accounting

| outcome | rows |
|---|---|
| answered, matches doc status | 7 (ex1 1, 3, 5, 8, 14, 15, 16) |
| answered, doc gives value only | 7 (ex1 2, 9, 10, 11, 17, 18, 19) |
| answered, doc status not stated | 2 (ex1 4, 12; row 12 measures defect 1 at Steps 6, which fits the doc l.764 "refuted at length six") |
| InvalidInput (PROPOSED syntax) | 3 (ex1 6, 20, 21) |
| Unsupported, Import not admitted | 18 (ex1 22-38, 43) |
| Unsupported, 64-bit rational range | 1 (ex1 13) |
| Unsupported, non-Graded mg forms | 9 (mg 56, 57, 60, 61, 62, 65, 66, 67, 69) |
| total | 47 |

Why the 18 GentleMemory rows stop at the Import: see the section "Why the 18 GentleMemory rows stop" below.

Divergence = an answered row whose status differs from the document's status word: 0. InvalidInput rows are not answered and are listed above, not counted as divergences (the document gives Checked for rows 6, 20 and 21, but they use forms it marks PROPOSED, which the grammar does not admit).

### Per-row table

| doc | row | module | request | doc answer | beyond | class | cause |
|---|---|---|---|---|---|---|---|
| ex1 | 1 | BeliefMemory | `DecisionQuotient` | Checked | Checked | match | answered |
| ex1 | 2 | BeliefMemory | `StatusRepair` | value: 225 classes (no status word) | Checked | VALUE | answered |
| ex1 | 3 | BeliefMemory | `(CheckUpdates StatusOnly)` | Refuted | Refuted | match | answered |
| ex1 | 4 | BeliefMemory | `(CheckBehavioral StatusOnly (Horizon (Steps 0)))` | not stated (Steps 0 = status agreement n | Checked | UNCLASSIFIED | answered |
| ex1 | 5 | BeliefMemory | `(CheckBehavioral StatusOnly (Horizon (Steps 1)))` | Refuted (inferred: P1 has 17 classes vs  | Refuted | match | answered |
| ex1 | 6 | BeliefMemory | `Staged2` | Checked | InvalidInput | - | stopped: PROPOSED syntax not in grammar |
| ex1 | 8 | BeliefMemory | `(Defects RoundedTV20)` | Checked | Checked | match | answered |
| ex1 | 9 | BeliefMemory | `(MeasureBehavioral RoundedTV20 (Horizon (Steps 1)))` | value: 1/10 (no status word) | Checked | VALUE | answered |
| ex1 | 10 | BeliefMemory | `(MeasureBehavioral RoundedTV20 (Horizon (Steps 2)))` | value: 1/4 (no status word) | Checked | VALUE | answered |
| ex1 | 11 | BeliefMemory | `(MeasureBehavioral RoundedTV20 (Horizon (Steps 3)))` | value: 1/2 (no status word) | Checked | VALUE | answered |
| ex1 | 12 | BeliefMemory | `(MeasureBehavioral RoundedTV20 (Horizon (Steps 6)))` | not stated (Within 1/2 refuted at length | Checked | UNCLASSIFIED | answered |
| ex1 | 13 | BeliefMemory | `(MeasureBehavioral RoundedTV20 (Discount (Rat 9 10)))` | value: 0.96 (no status word) | Unsupported | - | stopped: MeasureBehavioral: a rational left the 64-bit exact range |
| ex1 | 14 | BeliefMemory | `(CheckBehavioral RoundedTV20 (Within (Rat 1 5)))` | Refuted | Refuted | match | answered |
| ex1 | 15 | BeliefMemory | `(CheckBehavioral RoundedTV20 (Within (Rat 1 2)))` | Refuted | Refuted | match | answered |
| ex1 | 16 | BeliefMemory | `(CheckBehavioral RoundedTV20 (Within (Rat 1 5)) (Horizon (St` | Checked (inferred: h=1 defect 1/10 <= 1/ | Checked | match | answered |
| ex1 | 17 | BeliefMemory | `(Defects RoundedTV10)` | value: now 33/340, update 1 (no status w | Checked | VALUE | answered |
| ex1 | 18 | BeliefMemory | `(Defects Buckets7)` | value: now 1/5, update 1 (no status word | Checked | VALUE | answered |
| ex1 | 19 | BeliefMemory | `(Defects Capped7)` | value: now 4/11, update 1 (no status wor | Checked | VALUE | answered |
| ex1 | 20 | BeliefMemory | `FewestAtFifth` | Checked | InvalidInput | - | stopped: PROPOSED syntax not in grammar |
| ex1 | 21 | BeliefMemory | `FewestAtHalf` | Checked | InvalidInput | - | stopped: PROPOSED syntax not in grammar |
| ex1 | 22 | GentleMemory | `DecisionQuotient` | Checked | Unsupported | - | stopped: Import BeliefMemory (Only ...) not admitted (C-IMPORT, Later) |
| ex1 | 23 | GentleMemory | `(Defects RoundedTV20)` | value: now 5/104 (no status word) | Unsupported | - | stopped: Import BeliefMemory (Only ...) not admitted (C-IMPORT, Later) |
| ex1 | 24 | GentleMemory | `(MeasureBehavioral RoundedTV20 (Horizon (Steps 1)))` | value: 3/22 (no status word) | Unsupported | - | stopped: Import BeliefMemory (Only ...) not admitted (C-IMPORT, Later) |
| ex1 | 25 | GentleMemory | `(MeasureBehavioral RoundedTV20 (Horizon (Steps 4)))` | not stated (between 3/20 and 1/5) | Unsupported | - | stopped: Import BeliefMemory (Only ...) not admitted (C-IMPORT, Later) |
| ex1 | 26 | GentleMemory | `(MeasureBehavioral RoundedTV20 (Horizon (Steps 5)))` | value: 6/35 (inferred from length-five w | Unsupported | - | stopped: Import BeliefMemory (Only ...) not admitted (C-IMPORT, Later) |
| ex1 | 27 | GentleMemory | `(MeasureBehavioral RoundedTV20 (Discount (Rat 9 10)))` | value: 27/220 (no status word) | Unsupported | - | stopped: Import BeliefMemory (Only ...) not admitted (C-IMPORT, Later) |
| ex1 | 28 | GentleMemory | `(CheckBehavioral RoundedTV20 (Within (Rat 1 5)))` | Checked | Unsupported | - | stopped: Import BeliefMemory (Only ...) not admitted (C-IMPORT, Later) |
| ex1 | 29 | GentleMemory | `(CheckBehavioral RoundedTV20 (Within (Rat 3 20)))` | Refuted | Unsupported | - | stopped: Import BeliefMemory (Only ...) not admitted (C-IMPORT, Later) |
| ex1 | 30 | GentleMemory | `(CheckBehavioral Grid10x7 (Within (Rat 1 5)))` | Checked (inferred: all-futures defect 1/ | Unsupported | - | stopped: Import BeliefMemory (Only ...) not admitted (C-IMPORT, Later) |
| ex1 | 31 | GentleMemory | `(Defects RoundedTV10)` | value: now 33/340 (no status word) | Unsupported | - | stopped: Import BeliefMemory (Only ...) not admitted (C-IMPORT, Later) |
| ex1 | 32 | GentleMemory | `(Defects Buckets7)` | value: now 1/5 (no status word) | Unsupported | - | stopped: Import BeliefMemory (Only ...) not admitted (C-IMPORT, Later) |
| ex1 | 33 | GentleMemory | `(Defects Capped7)` | value: now 4/11 (no status word) | Unsupported | - | stopped: Import BeliefMemory (Only ...) not admitted (C-IMPORT, Later) |
| ex1 | 34 | GentleMemory | `BestBuckets` | Checked | Unsupported | - | stopped: Import BeliefMemory (Only ...) not admitted (C-IMPORT, Later) |
| ex1 | 35 | GentleMemory | `BestGrid` | Checked | Unsupported | - | stopped: Import BeliefMemory (Only ...) not admitted (C-IMPORT, Later) |
| ex1 | 36 | GentleMemory | `Fewest` | Checked (Conditional without proof repla | Unsupported | - | stopped: Import BeliefMemory (Only ...) not admitted (C-IMPORT, Later) |
| ex1 | 37 | GentleMemory | `WeakestGreedy` | Checked | Unsupported | - | stopped: Import BeliefMemory (Only ...) not admitted (C-IMPORT, Later) |
| ex1 | 38 | GentleMemory | `FewestDiscounted` | not stated (no sentence on FewestDiscoun | Unsupported | - | stopped: Import BeliefMemory (Only ...) not admitted (C-IMPORT, Later) |
| ex1 | 43 | GentleMemory | `FewestCenters` | Checked | Unsupported | - | stopped: Import BeliefMemory (Only ...) not admitted (C-IMPORT, Later) |
| mg | 56 | ItemGoals | `(CheckNow DaysLeft)` | Checked | Unsupported | - | stopped: CheckNow: Representation DaysLeft is outside the M0 fragment: Map days-left: Cases row 0 o |
| mg | 57 | ItemGoals | `(CheckNow NagForDays)` | Refuted | Unsupported | - | stopped: CheckNow: Representation NagForDays is outside the M0 fragment: Machine DaysGoal: Map days |
| mg | 60 | ItemGoals | `(CheckNow Cap3)` | Refuted | Unsupported | - | stopped: CheckNow: Representation Cap3 is outside the M0 fragment |
| mg | 61 | ItemGoals | `(CheckNow NagForCap3)` | Refuted | Unsupported | - | stopped: CheckNow: Representation NagForCap3 is outside the M0 fragment: Encode map nag targets Boo |
| mg | 62 | ItemGoals | `DaysMemory` | value: 4 classes (no status word) | Unsupported | - | stopped: MinimizeForQueries: Machine DaysGoal is outside the M2 fragment |
| mg | 65 | ItemGoals | `(CheckAbstractionMap ToDeadline)` | Checked | Unsupported | - | stopped: CheckAbstractionMap: AbstractionMap ToDeadline is outside the M0 fragment |
| mg | 66 | ItemGoals | `DeadlineMemory` | value: 4 classes (no status word) | Unsupported | - | stopped: MinimizeForQueries: Machine NagByDeadline is outside the M2 fragment |
| mg | 67 | ItemGoals | `(CheckNow AntiAsNag)` | Checked | Unsupported | - | stopped: CheckNow: Representation AntiAsNag is outside the M0 fragment |
| mg | 69 | ItemGoals | `AntiNagMemory` | value: 4 classes (no status word) | Unsupported | - | stopped: MinimizeForQueries: Machine AntiNagGoal is outside the M2 fragment |


Before = WX-MAPCALL base 39656e7 (e2e_before). After = this branch, final build (Rat-canon + F1 Div/Rat in Graded Body + F2 Sub gated on Graded).
answered = Checked + Refuted. divergence = an answered row whose status differs from the status word in examples_e2e/doc_expected.tsv.

### Per-document counts

| doc | mode | rows | answered before -> after | Unsupported before -> after | InvalidInput before -> after | divergence before -> after |
|---|---|---|---|---|---|---|
| ex1 | release | 61 | 0 -> 0 | 61 -> 61 | 0 -> 0 | 0 -> 0 |
| ex1 | beyond | 61 | 0 -> 16 | 61 -> 42 | 0 -> 3 | 0 -> 0 |
| ex2 | release | 15 | 5 -> 5 | 9 -> 9 | 0 -> 0 | 0 -> 0 |
| ex2 | beyond | 15 | 5 -> 5 | 9 -> 9 | 0 -> 0 | 0 -> 0 |
| ex3 | release | 32 | 0 -> 0 | 32 -> 32 | 0 -> 0 | 0 -> 0 |
| ex3 | beyond | 32 | 0 -> 0 | 32 -> 32 | 0 -> 0 | 0 -> 0 |
| ex4 | release | 36 | 0 -> 0 | 36 -> 36 | 0 -> 0 | 0 -> 0 |
| ex4 | beyond | 36 | 8 -> 8 | 28 -> 28 | 0 -> 0 | 0 -> 0 |
| ls | release | 37 | 0 -> 0 | 35 -> 35 | 2 -> 2 | 0 -> 0 |
| ls | beyond | 37 | 1 -> 1 | 28 -> 28 | 2 -> 2 | 0 -> 0 |
| mg | release | 92 | 7 -> 7 | 85 -> 85 | 0 -> 0 | 0 -> 0 |
| mg | beyond | 92 | 29 -> 29 | 61 -> 61 | 0 -> 0 | 0 -> 0 |
| wx | release | 33 | 0 -> 0 | 33 -> 33 | 0 -> 0 | 0 -> 0 |
| wx | beyond | 33 | 3 -> 3 | 20 -> 20 | 0 -> 0 | 0 -> 0 |

### Byte-diff listing

Main run (bd_r9): every tracked .metta under docs/e0 and tests at that time (294 files x 2 modes = 588 runs per side). Ref = WX-MAPCALL build (dcalc_ref_f3, 39656e7); new = this branch final build. Pinned backend. 15 outputs differ, all in beyond mode; release mode is byte-identical for all 294 files.

| file | mode | lines changed | rows whose status changed | note |
|---|---|---|---|---|
| docs/e0/docs/03_four_worked_examples/validation_bundles/ex1_belief_memory/belief_memory.metta | beyond | 40 | 19 | ex1 Graded rows now answered (see per-doc table) |
| docs/e0/docs/04_omega_memory_goals_part1/validation_bundle/memory_goals.metta | beyond | 14 | 0 | reason text only (MotivationGrid CheckImplementation stays Unsupported, later gate named) |
| docs/e0/docs/05_live_memory_part2/validation_bundle/memory_goals.metta | beyond | 14 | 0 | reason text only (MotivationGrid CheckImplementation stays Unsupported, later gate named) |
| docs/e0/docs/06_wmtm_worked_example/validation_bundle/memory_goals.metta | beyond | 14 | 0 | reason text only (MotivationGrid CheckImplementation stays Unsupported, later gate named) |
| tests/dcalc/m0_cases_logic/fixtures/logic_unsupported.metta | beyond | 2 | 1 | Graded logic form now admitted beyond release |
| tests/dcalc/wx_graded/fixtures/wb_pos.metta | beyond | 6 | 3 | new WX-GRADED fixture; ref build refuses it |
| tests/dcalc/wx_graded/fixtures/wb_rel.metta | beyond | 4 | 2 | new WX-GRADED fixture; ref build refuses it |
| tests/dcalc/wx_graded/fixtures/wb_rel2.metta | beyond | 2 | 1 | new WX-GRADED fixture; ref build refuses it |
| tests/dcalc/wx_graded/fixtures/wg_body.metta | beyond | 6 | 3 | new WX-GRADED fixture (review 1 F1); ref build refuses it |
| tests/dcalc/wx_graded/fixtures/wg_eqn.metta | beyond | 6 | 3 | new WX-GRADED fixture (review 1 F3); ref build refuses it |
| tests/dcalc/wx_graded/fixtures/wg_neg.metta | beyond | 4 | 0 | new WX-GRADED fixture; ref build refuses it |
| tests/dcalc/wx_graded/fixtures/wg_pos.metta | beyond | 6 | 3 | new WX-GRADED fixture; ref build refuses it |
| tests/dcalc/wx_graded/fixtures/wg_rel.metta | beyond | 4 | 2 | new WX-GRADED fixture; ref build refuses it |
| tests/dcalc/wx_graded/fixtures/wl_neg.metta | beyond | 6 | 3 | new WX-GRADED fixture; ref build refuses it |
| tests/dcalc/wx_graded/fixtures/wl_pos.metta | beyond | 6 | 3 | new WX-GRADED fixture; ref build refuses it |
| tests/dcalc/wx_graded/fixtures/wo_neg.metta | beyond | 2 | 1 | new WX-GRADED fixture; ref build refuses it |
| tests/dcalc/wx_graded/fixtures/ws_neg.metta | beyond | 2 | 1 | new WX-GRADED fixture; ref build refuses it |
| tests/dcalc/wx_graded/fixtures/wg_fail.metta | beyond | 8 | 1 | review-1 F2 fixture: GFP Unsupported -> Checked; GZQ/GZR/GNQ stay Unsupported, reason now names (Failed NonPositiveDivisor) |

The three fixtures added after that run (wg_body, wg_eqn, ws_crisp; commit b68a138) were byte-diffed separately with the same ref and new builds (no src/dcalc file changed in between): 6 runs, 2 differ (wg_body and wg_eqn, beyond only; listed above), ws_crisp is identical in both modes (Crisp Sub stays refused, as intended). The review-1 fixture wg_fail (8858ca3) was byte-diffed the same way (bd_v2_4, same ref build, new = ee50e4b build): 2 runs, release identical, beyond differs (listed above). Total: 298 files x 2 modes = 596 runs per side, 18 outputs differ, all in beyond mode; release mode is byte-identical for all 298 files.

## Why the 18 GentleMemory rows stop

Each of these rows reports "Representation X is outside the M2 fragment" with no reason suffix. The cause chain is in the admission code. GentleMemory declares `(Import BeliefMemory (Only Count Belief Status ... add-pos add-neg ... tv-grid-20 ...))`. Lowering returns -2 (not admitted) for the Import form. `src/dcalc/model.c` (admission loop, l.1593-1598, "imported names come from another module: outside M0") then puts every name in the Only list into the module's skipped list. `Machine Report (States Belief)` and the local representations (RoundedTV20, Grid10x7, ...) use those imported names, so they are skipped too, and the request stop names the representation. The root cause is therefore that Import is not admitted, and Graded support does not change that. The wx-survey classed these 18 rows C-LOGIC-GRADED (17 also C-PROFILE-SPLIT;C-DIV-CASES) by their first stop. Now that Graded is handled, the next stop is the Import. The survey has no class for cross-module Import (its only Import class is C-IMPORT-INLINER, for ex3).

## Tests and gates

- `tests/dcalc/wx_graded/run_wx_graded.py` (run-all step `wx_graded`): 14 fixtures in `tests/dcalc/wx_graded/fixtures/` (wb_*, wg_* incl. wg_fail, wl_*, wo_*, ws_*), each run through the real CLI in both modes. Result on run-all v2r1 (ee50e4b): 63 PASS lines, 0 FAIL, all 14 fixtures.
- `tests/dcalc/wx_graded/run_wx_graded_mutants.py` (run-all step `wx_graded_mutants`): 1 unpatched control plus 19 source mutants (eq_unnormalised_rat, div_rounds_to_float, if_logic_swapped, if_lazy_swapped, eq_negated, not_identity, and_as_or, or_as_and, le_as_lt, lt_as_le, min_as_max, max_as_min, quot_rounds_up, rem_off_by_one, sub_operands_swapped, body_div_not_admitted, sub_not_gated_on_graded, failed_value_as_zero, failed_value_not_unsupported). The unpatched control must pass every fixture. Each mutant must make run_wx_graded exit non-zero, with FAIL lines in every fixture named for that mutant. Result on run-all v2r1 (ee50e4b): PASS (control clean, 19 of 19 mutants killed; 306.8 s).
- Full run-all (`tools/dcalc-run-all.sh`, pinned CaDiCaL/cake_lpr backend, one run under a lock) on ee50e4b (run-all v2r1; later commits change REPORT.md only): PASS (dcalc-run-all PASS, rc=0, 60 steps including the new e2e_fresh, no step exited non-zero; e2e_fresh 0 of 18 committed files stale, 366 s).
- Base: this branch stacks on the WX-MAPCALL branch head 39656e7, which is not merged to main yet (main is 6f57cda, the merge-base). Review or merge WX-MAPCALL first, or read this diff against 39656e7.

## Revision history

- Review 1 (reviewer.sol, failed) F1, stale e2e tables: the examples_e2e tables had been regenerated at 2ecd5dd, before b68a138 restricted `Sub` to Graded profiles, so the committed `mg_beyond.tsv` and `doc04_omega_memory_goals.md` still showed 4 target mg rows (DaysLeft, DaysMemory, ToDeadline, DeadlineMemory) as Checked while the binary returns Unsupported. Fixed in a9e4a3c: everything was regenerated from the final binary with the pinned backend. The 4 rows are now Unsupported, which matches the prose accounting above and the mg counts (29 answered / 61 Unsupported), so those are unchanged. The regeneration also changed one ex3 row (BCchecked), in its reason text only. Its status stays Unsupported, and it now stops at the States/Methods carrier instead of the Body, because Body Div/Rat now lowers. To keep the tables from going stale again there is a new gate, `tests/dcalc/examples_e2e/check_e2e_fresh.py` (run-all step `e2e_fresh`). It re-runs every worked-example request with the current binary into build/e2e_fresh, rebuilds the tables there, and fails if any committed `out/*.tsv` or `doc0N_*.md` differs. It also fails if the proof backend is not pinned: without the pin, the ex2 CheckBlockPartition rows come out Conditional, as a pilot without the SHA256 pins showed.
- Review 1 F2, no Graded failure-value coverage: new fixture `fixtures/wg_fail.metta`. GFP is a Graded `(Quot 5 2)` and gives Checked (the positive control). GZQ `(Quot 5 0)`, GZR `(Rem 5 0)` and GNQ `(Quot 5 -2)` are Graded and each gives Unsupported naming `(Failed NonPositiveDivisor)` (no carrier holds the failure value yet), never Checked, Refuted or InvalidInput. In release mode all 4 rows are Unsupported. There are also 2 new mutants: `failed_value_as_zero` (a non-positive divisor returns 0) and `failed_value_not_unsupported` (the Unsupported guard for a failure value is disabled). Both are killed by wg_fail (committed in 8858ca3).
