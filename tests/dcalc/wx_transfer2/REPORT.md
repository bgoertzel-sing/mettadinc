# WX-TRANSFER-2 (t-2026-12-04-mettadinc-wx-transfer-2-v2): Body-map responses, Free*/Dir carriers, Only-name duplicate check

Base: mettadinc main 045b740 (PR #75). Byte-diff against main over all 341 tracked `.metta` files, both modes (rev 7, `bytediff_main_vs_rev7.txt`): every release output of a file that exists on main is byte-identical; the one release change is the new fixture `wx2_only_dup_crisp` (2 rows, Checked to InvalidInput), from the Only-name duplicate check that rev 6 applies in both modes.

## What changed (src/dcalc)
- ops_transfers.c
  - A Body Response map is tabulated on States x Methods (`tr_tab_body`). Its From must be `(Product States Methods)`, written inline or as a declared Product carrier. A Product over other carriers, or one missing a factor, is InvalidInput. A type-form or other From is Unsupported. Tables are cached per module digest.
  - A map value that the literal rows do not give is evaluated by `dc_eval_map_at` and memoised. This covers a Cases row with a pattern, e.g. ex3's `((Tuple $r $c) (Tuple $c (Sub 4 $r)))`, and a Body map, used as StatePullback, MethodPushforward, Symmetry or observer. A fragment limit met there (`tr_frag`) turns the request into Unsupported with that reason. It never yields a verdict and never yields InvalidInput.
  - `(Gauge Member Sym1 Sym2 ...)`: each symmetry generates the gauge group. Before, this was a wrong InvalidInput on doc03's FullGauge/StaleGauge.
  - `(GaugeFrom ...)` is refused as Unsupported. doc03 marks it PROPOSED, and before this change it was silently ignored.
- model.c
  - `Sub` is lowered in Crisp modules with NatArith, beyond release (it was Graded only). Needed by ex3's dihedral cell maps.
  - `(Product C1 .. Ck)` is accepted as the domain of a called map.
  - Called Body maps read Crisp logic (If/Eq/And/Or/Not/GetTuple) inside a Subset Body predicate (beyond only) and inside the transfer engine's evaluations. Outside them, Crisp Body maps keep their WX-MAPCALL fragment.
  - New: `dc_eval_body_map` and `dc_eval_map_at`.
- api.c
  - The import inliner's closure is seeded by every Only name, not only MethodSystem/Transfer/Derive. An imported `Grid` brings `Coord`, and `FreeA` brings its predicate.
  - Do 3: a module that imports a name via Only and also declares it is InvalidInput (`m6_only_redeclared`), for every module in both
    modes, whatever its Use list (rev 6, review 5).

## Choices the order left open (decided by its criteria)
- **Sub in Crisp + NatArith (beyond).** ex3's carriers FreeB/FreeC and every cell map stop on `Sub` otherwise (Do 1: row 2, and the
  maps behind all rows). Sub is a Core primitive in the registry; it was lowered only for Graded (WX-GRADED kept Crisp answers
  byte-identical in that task). Release mode is unaffected (allow_nat needs --beyond-release).
- **Crisp logic in called Body maps, only inside Subset Body predicates and the transfer engine.** ex3's `progress`, `docking` and
  PalletBay's `blocked` are Body maps with If/Eq/Or/Lt called from a predicate or response. Outside these two places Crisp Body
  maps keep the WX-MAPCALL fragment, so no other answer moves for this reason.
- **Only closure for every Only name.** SkillShareDock imports `Grid` without `Coord`; with the closure limited to
  MethodSystem/Transfer/Derive, Grid and every Free* carrier were skipped (Do 1: rows 22-28). Spec l.1751: imported names keep their
  home meaning, which for a Product carrier includes its factors.
- **(Gauge M S1 S2 ...)** and **GaugeFrom**: needed so no ex3 row gets a wrong answer once its carriers are admitted (FullGauge was
  InvalidInput, FromBase would have been Refuted by ignoring GaugeFrom; the document says Checked for both).
- **Soundness rule for evaluated maps:** any fragment limit met while evaluating a map in a transfer request makes the request
  Unsupported (`tr_frag`), whatever the remaining values would conclude.

## Results
- Do 1 (main 045b740, beyond): all 32 ex3 rows Unsupported; first refusals in `step1_ex3_first_refusals.tsv`:
  19 Body response (C-BODY-RESP), 7 import closure (C-IMPORT-CLOSURE, SkillShareDock), 3 request not implemented,
  2 premise (ABchecked), 1 Sub in Crisp (FreeB).
- Final (this branch, beyond), `final_ex3_accounting.tsv`: **21 of 32 answered, all equal doc03 (13 Checked, 8 Refuted), 0 divergences.**
  Still stopped: 7 C-KERNEL-GRADED (rows 14-19, 28: KernelOf needs crisp 0/1 member degrees, ex3 rewards are 0, 1/2, 1),
  3 C-REQ-NOT-IMPL (rows 5, 20, 21: FindTransfers/TransportSkill, the next step), 1 C-GAUGEFROM (row 13: PROPOSED GaugeFrom).
- Per-document before/after: `before_after_e2e.txt` (rev 4: value answers compared by class count, 0 DIFFERS; see Review 3 fix). Only ex3 beyond and mg beyond change. mg beyond rows 56, 62, 65, 66
  (ItemGoals: CheckNow DaysLeft, DaysMemory, CheckAbstractionMap ToDeadline, DeadlineMemory) go Unsupported -> Checked because
  Sub is now lowered in Crisp NatArith modules; all four equal doc04 Table 7 (62 and 66: partitions of 4 classes, as the document).
  mg beyond row 57 (ItemGoals `(CheckNow NagForDays)`) stays Unsupported (doc04 expects Refuted, not reached in this step), but
  its reason text changes for the same cause. Base: `Machine DaysGoal: Map days-left: Cases row 0 of a type-form map uses an
  operator outside the M0 fragment ...` (the Sub in days-left). With Sub lowered in Crisp NatArith that obstacle is gone, so the
  check reaches the next one: `Encode map nag targets Bool; a (To Bool) map is lowered only as an Observe port`. Keeping the old
  text would report as unsupported a form this step admits in beyond mode (rows 56/62/65/66 answer through it), so the row is listed here as an
  intended change caused by the same form; the status word is unchanged. No other mg row changes (git diff of mg_beyond.tsv vs base 045b740: rows 56, 57, 62, 65, 66 only).
  Every other e2e table (ex1, ex2, ex4, ls, wx, both modes; all release tables) is byte-identical.
- Independent replay: `replay_m6.py` (own reader and evaluator) recomputes all 21 answered ex3 rows and the wx2 fixtures; ex3 is
  now a run_m6_gates case with tamper canaries (status flips, defect edits, verdicts on unimplemented requests are rejected).

## Gates and mutants (Do 4)
- `tests/dcalc/m6/fixtures/wx2_body.metta` (10 rows): Body responses over `(Product FreeP Dir)` and over a declared Product carrier,
  Subset carrier with a Body predicate calling a Cases map; PQ exact (Checked), PQnaive Refuted with witness, Within 1/2 Checked,
  value pullback Refuted, multi-symmetry gauge Checked, a non-symmetry in the gauge Refuted; negatives: Product missing the Methods
  factor (InvalidInput), type-form From (Unsupported), a response with no value (InvalidInput), an operator outside the fragment
  (Unsupported).
- `tests/dcalc/m6/fixtures/wx2_only_dup.metta` (4 rows): DupOk answers (control); DupMs (MethodSystem B imported and redeclared)
  and DupMap (Map ra imported and redeclared) are InvalidInput (main 045b740 answers Refuted on both).
- ex3 `skill_share.metta` (32 rows) is a run_m6_gates case: release all Unsupported, beyond statuses pinned, independent replay,
  tamper canaries (including verdicts forged on FindTransfers/TransportSkill rows, which the replayer rejects).
- Mutants (`run_wx_transfer_mutants.py`, now 3 at a time): subset_pred_negated (caught by wx2_body, skill_share),
  product_factor_missing (wx2_body), body_resp_off_by_one (wx2_body, skill_share), dup_only_accepted (wx2_only_dup), plus the six
  WX-TRANSFER mutants; the unpatched control passes.
- Existing Transfers/M6 fixtures: statuses unchanged in run_m6_gates; bytes: see "Byte-diff against main (Do 6)" below.

## WX-GRADED gate updated (Sub in Crisp)
WX-GRADED (b68a138, its review 1 F2) pinned Sub as Graded-only: `run_wx_graded.py` required `WSC1 (CheckNow DaysLeft)` in
`ws_crisp.metta` (the mg ItemGoals module, Crisp) to stay Unsupported in both modes, and its mutant `sub_not_gated_on_graded`
removed that profile test. Admitting Sub in Crisp NatArith modules (needed for ex3, above) changes the beyond answer, so:
- the gate now expects Unsupported in release (unchanged, allow_nat is beyond-only) and Checked beyond, as doc04 Table 7 and the
  mg rows 56/62/65/66; the six Sub-free *Memory goals still must be Checked;
- the mutant is now `sub_not_admitted_in_crisp` (Sub back to Graded-only), killed by ws_crisp beyond;
- the ws_crisp header comment says so. The survey notes (`examples_e2e/survey/`) and the WX-GRADED REPORT are historical and
  were left as they are.
This reverses an earlier reviewed scope choice, so it is called out here for the reviewer; WX-GRADED made it to keep Crisp answers
byte-identical within that task. Sub in Crisp maps is not new to the documents: doc03 uses it in ex3's Crisp cell maps
(l.1823-1824, 1835), and doc04 Table 7 gives answers for the ItemGoals rows.

## Full suite
`tools/dcalc-run-all.sh` on the final code head 68ee6f9 (rev 2, after the review 1 fixes): PASS (`dcalc-run-all: PASS`), all 60 timed steps exit 0, 61 sections counting the final resources table, the same count as the rev 1 run (2026-12-15, 12:02-13:11 UTC). Earlier run on afe3ed3 (rev 1): PASS, 61 steps all exit 0 (2026-12-15, 09:18-10:13 UTC). An earlier run failed
only `cetta_smoke` for an environment reason: the cetta submodule was not initialised and CPATH was unset. It passed after the
submodule was initialised at its pinned commit 4c285a9 and the toolchain env was sourced, with no code change.

## Review 1 fixes (rev 2)
- High: the Only-name duplicate check (`m6_only_redeclared`) and the inliner's rename-collision check (`m6_declared`) recognised
  only the six heads `m6_kind` copies (Carrier, Map, Tolerance, MethodSystem, Transfer, Derive). Both now use `m6_any_decl`: any
  head in the registry's declarations list (`dc_reg_decl`, the list admit.c's scan_module reads: Symmetry, Machine,
  Representation, Measure, ...) named by a symbol. New fixture module `DupSym` (a Symmetry named like the imported Transfer AB)
  answers InvalidInput; `run_m6_gates` wx2_only_dup now wants 5 rows. Mutants `dup_only_accepted` and `dup_only_m6kind`
  (the second restores the six-head test) are both caught.
- Same gap, one step further: the inliner's rename check (a home declaration that the import copies without Only naming it,
  whose name the module also uses) still tested only the six heads, so a local Symmetry id-s next to a copied Map id-s left two
  declarations of id-s in the inlined module (a plain module with both is InvalidInput "duplicate declaration"). It now uses
  `m6_any_decl` too and renames the copy (DupHome__id-s). Lookups are head-qualified, so statuses do not change; fixture module
  `DupHid` answers Refuted like DupOk, and a run_m6_gates check pins its binding digest (renamed b0308909..; the old inliner gave
  eebd2d31..). Mutant `dup_hid_m6kind` restores the six-head test there and is caught.
- The run_m6_gates canary rule "at least one per row" was a total count. It now requires an applied canary on every replayable
  row (Checked/Refuted/Unsupported); InvalidInput rows have no witness to edit. All 12 cases pass under the new rule.

## Review 3 fix (rev 4)
Review 3 found that `before_after.py` compared only the status word with the first word of the document's answer, so
`before_after_e2e.txt` marked mg beyond rows 62 (`DaysMemory`) and 66 (`DeadlineMemory`) as `DIFFERS FROM DOCUMENT`: doc04
gives a value (`value: 4 classes`), dcalc answers `Checked`. Both answers were right (a Partition of 4 blocks); the
accounting was wrong.
- `run_e2e.py` has a new option `--raw DIR` that also saves each run's full dcalc stdout as `DIR/<doc>_<mode>.out`. The
  tables it writes are unchanged.
- `before_after.py` takes that directory as an optional third argument. When the document answer is `value: N classes` and
  dcalc answers Checked/Refuted, it counts the top-level `(Block ...)` forms in the answer's `(Partition ...)` and says
  `equals document` only if the count is N, else `DIFFERS FROM DOCUMENT` with both numbers. Other value answers (no class
  count) are labelled `VALUE (not compared)`, as `make_tables.py` does. A final tally line counts the labels.
- Regenerated `before_after_e2e.txt` (base tables = `examples_e2e/out` at 045b740; after = this branch, run_e2e with the
  pinned proof backend, `--raw`): 34 changed rows, 25 `equals document`, 9 `not answered`, 0 `DIFFERS`. Rows 62 and 66
  read `equals document (value: 4 classes; dcalc Checked, Partition of 4 blocks)`.
- Canary: with one Block removed from the DaysMemory answer in a copy of the raw output, row 62 reads
  `DIFFERS FROM DOCUMENT (document 4 classes; dcalc Checked, Partition of 3 blocks)` and the tally shows DIFFERS 1.
- No dcalc code change; the e2e tables from this run are byte-identical to the committed `examples_e2e/out`.

## Review 4 fixes (rev 5)
- High: `dc_eval_body_map` (model.c) returned any evaluated value, so the transfer table engine could tabulate a Body
  response outside its `To` carrier. It now checks the codomain as a called map does (WX-MAPCALL, model.c `in_dom`): a value
  outside `To` is no value (status InvalidInput, reason "respond-out-a gives 5, outside its To carrier Reward, so it has no
  value"). A `To` whose values the engine cannot check gives 2 (outside the fragment, Unsupported), never Checked. A declared
  Enum carrier that admission keeps out of `m->car` (Reward lists `(Rat 1 2)` without Use Contracts) is checked against
  its listed elements, with rationals compared canonically.
- New wx2_body row `POut`: OutA and OutB both answer 5 on every cell, outside Reward. Before the fix this was a wrong
  `Checked`; now it is InvalidInput in beyond mode and Unsupported in release. run_m6_gates pins it (11 rows).
- New mutant `body_codomain_unchecked` (the check disabled) is caught by wx2_body. All 15 mutant lines PASS, control
  included (`run_wx_transfer_mutants.py`, rc 0). `run_m6_gates.py`: PASS.

## Byte-diff against main (Do 6)
Every tracked `.metta` (340 files) was run in both modes (680 outputs) with dcalc built at main 045b740 and with this
branch (rev 5), using the same files, and compared byte for byte (exit code, stdout, stderr). Full list and per-row status
changes: `bytediff_main_vs_rev5.txt`.
- Release mode: all 340 outputs are byte-identical to main.
- Beyond mode: 333 are identical; 7 differ, all in rows this order targets. No row goes from Checked to Refuted or back.
  - ex3 skill_share: 21 rows go from Unsupported to an answer (13 Checked, 8 Refuted); 11 stay Unsupported (the
    documented refusals).
  - memory_goals (doc04, doc05, doc06 bundles, the same module): rows 56, 62, 65, 66 go from Unsupported to Checked
    (Sub in Crisp NatArith, doc04 Table 7).
  - ws_crisp (WX-GRADED fixture): 8 rows go from Unsupported to Checked. These are 4 queries, each run twice in the file:
    CheckNow DaysLeft, DaysMemory, CheckAbstractionMap ToDeadline, DeadlineMemory. This is the Sub-in-Crisp admission;
    see the WX-GRADED section.
  - wx2_body (new fixture): main answers all 11 rows Unsupported.
  - wx2_only_dup (new fixture): DupMs, DupMap, DupSym go from Refuted to InvalidInput (duplicate Only names).
- Against the rev 2 binary (68ee6f9), the rev 5 binary changes only wx2_body (the new POut row).

## Review 5 fix (rev 6)
- High: `m6_only_redeclared` (api.c) returned early unless the module had `(Use Contracts)` or `(Use Transfers)`, and
  `dc_eval_request` called it only in beyond mode (`g_beyond && ...`). The reviewer's case, a plain Crisp module (no Use)
  that imports `S` via `(Import CrispHome (Only S))` and declares its own `Carrier S`, so answered Checked in both modes.
  Rev 6 removes both gates. Any module that imports a name via `Only` and also declares it is now refused as InvalidInput
  in release and beyond mode, before evaluation and whatever its Use list ("Import CrispHome: Only names S, which this module
  also declares ...").
- New fixture `m6/fixtures/wx2_only_dup_crisp.metta` (no Use anywhere): `UseDup` (the reviewer's Carrier S case),
  `UseDupMap` (redeclares the Only-imported Map `obs`) and the control `UseOk` (imports `T`, declares no `T`), each asking
  `CheckNow R`. Main 045b740 answers Checked for all three in both modes. Rev 6 answers UseOk Checked and UseDup and
  UseDupMap InvalidInput, in both modes. `run_m6_gates.py` pins both modes (2 new rows): 240 PASS, 0 FAIL.
- Mutants: `dup_only_accepted` is retargeted to the ungated call. Two new mutants each put one old gate back:
  `dup_only_beyond_only` (`g_beyond &&` on the call) and `dup_only_uses_gated` (the Use Contracts/Transfers early return).
  `wx2_only_dup_crisp` catches both. `run_wx_transfer_mutants.py`: 16 PASS lines, 0 FAIL, rc 0: the unpatched control passes and all 15 mutants
  are caught (16 cases = 1 control + 15 mutants; corrected in rev 8, earlier results said "mutants 16/16").
- Byte-diff against main, rev 6 (same method as Do 6; listing was `bytediff_main_vs_rev6.txt`, replaced in rev 7 by `bytediff_main_vs_rev7.txt`). All 340 tracked `.metta`
  files were run in both modes (680 outputs) with dcalc built at main 045b740 and at rev 6, with the toolchain and
  proof-backend env sourced. Release mode: all 340 outputs are byte-identical to main, so removing the beyond-only gate
  changes no existing release answer. Beyond mode: 8 differ. Seven are the rev 5 set with the same status changes,
  row by row. The eighth is ex1 belief_memory: main hit the 300 s per-file cap (TIMEOUT) and rev 6 finished. Run again without the cap (same env, 317 s), main gives output byte-identical to rev 6, so this
  is timing only, not an answer change.
  Against rev 5 (c71ca14), the only changed output is that same belief_memory file. Both runs use the same set of
  tracked files, so the new fixture is not in the listing. It was run separately with both binaries: main gives Checked x3
  in both modes, and rev 6 gives the rows pinned above.
- Correction (review 6): the rev 6 claim "Release mode: all 340 outputs are byte-identical" left out the new fixture,
  whose release output does change, and its separate check compared statuses only. See the rev 7 section.

## Review 6 fix (rev 7)
- Medium (Do 6 / A3): the byte-diff now covers every tracked `.metta` at 64b71a3: 341 files x 2 modes = 682 outputs,
  compared byte for byte (exit code, stdout, stderr) between dcalc built at main 045b740 and this branch. Listing:
  `bytediff_main_vs_rev7.txt` (replaces `bytediff_main_vs_rev6.txt`, which covered 340 files). The 340 older files reuse
  the rev 6 runs; `wx2_only_dup_crisp.metta` was run with both binaries through the same run body as
  `metta_bytediff.py run` (same cwd, args, 300 s cap, output format).
  Result: 10 of 682 outputs differ, 0 only on one side.
  - Release (341 outputs): 340 byte-identical. 1 changed: `wx2_only_dup_crisp` release, 2 rows. UseDup and UseDupMap go
    from Checked to InvalidInput ("Import CrispHome: Only names S / obs, which this module also declares ..."); UseOk is
    byte-identical. This is the release-mode change review 5 asked for: a module that redeclares an Only-imported name is
    refused in both modes. No release output of a file that exists on main changes.
  - Beyond (341 outputs): 332 identical, 9 changed: the 8 listed for rev 6 (7 targeted files plus the belief_memory
    timing case) and `wx2_only_dup_crisp` beyond, which has the same 2 row changes and is byte-identical to its release output.
- Low: the base is 045b740 (the parent of the first task commit), not 68efadda (see the review 7 fix below).
- No dcalc code change in rev 7; only this report and the listing.

## Review 7 fix (rev 8)
- Mutant count: `MUTANTS` has 16 cases, 1 unpatched control and 15 mutants. The evidence is "control passes, 15/15
  mutants caught", not "mutants 16/16" (rev 6 and rev 7 results). The rerun numbers are unchanged.
- Base: the review range is `045b740..HEAD` of this branch (rev 8: 631eea3 plus this report-only commit). 045b740 is
  the parent of the first task commit 1a06914. The result's Code section shows base 68efadda: that is the base the
  hive recorded when the task was accepted (12-04), an ancestor of 045b740, and the hive keeps it (cos, answer 1 of
  12-15). 68efadda..045b740 is the T-TRANSFER work already merged in PR 75, not part of this task.
- No code change in rev 8.
