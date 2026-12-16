# WX-BVTABLE (t-2026-12-16-mettadinc-wx-bvtable): BitVectors on the table engine, ex1 ReceiptLedger rows 48-61

## Summary

The order asked for the BitVector carriers and operators of Ben's documents (SetBit, Slice, PopCount, BitOr, BitAnd, BitXor, IsZero, Meet) on the table engine, beyond release only and marked as ours, so that ex1 ReceiptLedger rows 48-61 could be answered. They are now in. Carriers are enumerated up to (BitVector 12), 4096 elements. Anything larger is refused as Unsupported with the bound named, and is never truncated. Of the 14 rows, **10 now equal document 3** (5 Checked, 5 Refuted), **none differ from it**, and 4 are still unanswered, each with a named next cause. Rows 50 and 57 hit C-BEH-MERGE: behavioral claims on a machine with Merge ports are not on the table engine. Rows 54 and 55 hit C-PRODUCT-BOUND: the Triple carrier has 64^3 elements, above the 4096 bound. Review 1 found that memory_goals rows 83-89 (doc04/05/06 bundles), which Meet had made answerable, were answered while their (Pairs P) field was ignored: the claim holds only over the pairs P, but the engine audited all pairs. Such an Implementation is now refused as Unsupported, with a reason that names the pair relation, so rows 83-89 stay Unsupported as at the start (only the reason changed).

No release output changed. The binary changes 7 outputs, all beyond release and all listed below: 6 found by the byte-diff of 690 outputs, plus ex1 belief_memory.metta beyond, which times out in the byte-diff on both binaries and was compared by a separate full run. (The byte-diff shows a 7th difference, bvt_negative.metta release, only because a request was added to that fixture; the start binary gives the same output on it.) dcalc-run-all on 0816d05 (Do 8 changes no code) passed all 62 steps. That includes cetta_smoke, which failed in result 1 because the cetta submodule in this worktree was empty; the pinned 4c285a9 is now cloned there. Nothing needs a decision. Open for later: C-BEH-MERGE and C-PRODUCT-BOUND (rows 50, 54, 55, 57). The branch hive/t-2026-12-16-mettadinc-wx-bvtable is committed locally and not pushed.


Start commit d7a4361 (the reviewed step 4c branch hive/t-2026-12-16-mettadinc-wx-findtransfers; main did not contain
it yet; the hive-recorded base ac43a03 is its ancestor).  Everything below is beyond release only and marked "ours"
in the code (andy, DECISIONS 2026-12-02, T-BVTABLE).  Release-mode outputs are unchanged (byte-diff below).

## What changed

- **BitVector carriers (Do 2, model.c admit_carrier).** `(Carrier C (Of (BitVector n)) (All))` is enumerated on the
  table engine when the module uses BitVectors, beyond release, for 1 <= n <= `DC_BV_TABLE_MAX_BITS` = 12
  (2^12 = 4096 elements, the existing Product bound).  Above the bound the carrier is refused, Unsupported, with
  the reason "(BitVector n) (All) has 2^n elements, above the table engine bound of 2^12 = 4096 elements (T-BVTABLE),
  so it is not enumerated"; it is never truncated.  Width 0 is InvalidInput.
- **Bit order and width (fixed and documented, model.c "T-BVTABLE" block).** A value of `(BitVector w)` is the symbol
  `#b` followed by exactly w binary digits, most significant first (SMT-LIB notation).  Bit i, as SetBit and Slice
  index it, has weight 2^i: it is the last-but-i digit.  Element k of the carrier is the vector with value k
  (#b000000, #b000001, ...).  This is the reading of Ben's reference evaluator (doc03 ex1 bundle, metta_eval.py:
  carrier = range(2^n), `SetBit (w & ~(1<<i)) | (v<<i)`, `Slice (w >> lo) & (2^(hi-lo+1) - 1)`) and of our symbolic
  engine (ops_sym.c widen: bit i = (k >> i) & 1).  The witnesses read as the document's: #b000001 = {u1},
  #b010011 = {u1, u2, v1}.  In a BitVectors module beyond release the admission checker also accepts `#b...` as a
  literal (admit.c bv_literal), so the engine's printed values can be written back in Table maps.
- **Operators (Do 3, model.c eval_bv), semantics from metta_eval.py and doc03 s3.13 l.1173.** SetBit v i b, Slice v
  lo hi (both ends inclusive, width hi-lo+1), PopCount, BitOr, BitAnd, BitXor, IsZero.  What the sources leave
  undefined is refused, InvalidInput, with a reason: an operand that is not a BitVector value, a bit index or Slice
  range outside the width, a SetBit value other than 0 or 1, BitOr/BitAnd/BitXor or Eq on operands of different
  widths.
- **Meet (Do 3, model.c admit_tol, ops_contracts.c).** `(Meet t ...)`, doc03 s3.13 l.1174 "the pointwise minimum of
  tolerances", with components `(Pullback map tolerance)` or tolerance names on the same carrier.  As a distance it
  is the maximum of the component distances; it is tabulated at admission and evaluated by the contract engine.
  This is Ben's oracle's distance for TallyDistance (ex1_oracle.py dc = max of the two absolute differences).
  Other components are Unsupported.
- **Next refusals behind C-BV-TABLE, removed beyond release (choices left open by the order, made to reach the
  rows; release keeps the old behaviour):** (a) merge congruence up to 64 states instead of 32 (64^4 = 2^24 merge
  quadruples per port, the size of a (BitVector 6) ledger), and CheckNow, which evaluates no Merge port, is no
  longer stopped by that bound (ops_graded.c); (b) a Body Subset predicate in a Graded module, as WX-GRADED already
  allows Body maps (model.c admit_subset); (c) an Implementation whose Audit carrier is a Subset of the maps' From
  carrier audits the maps on its elements (ops_contracts.c, doc03 s3.10 CompactMergeSettled).  Before (c) the
  engine answered row 61 InvalidInput ("Ideal and Actual must map from the Audit carrier") on a valid module.
- **(Pairs P) refused (Do 7, review 1 F1; ops_contracts.c).**  An Implementation with a `(Pairs P)` field is
  Unsupported, with the pair relation named: the table engine audits all pairs of Audit, not only those related by
  P, so it must not answer such a claim.  This keeps memory_goals rows 83-89 Unsupported.
- No name of ReceiptLedger or belief_memory appears in the code (U1 below).

## Do 1: first refusals at the start commit (A1)

`step1_ex1_first_refusals.tsv` (commit c210f9a).  At d7a4361, beyond mode, all 14 rows ex1 48-61 are Unsupported:
rows 48-50 and 56-59 "Representation Counts / Compacted / CompactedSettled is outside the M0 (M2) fragment", rows
51-55 and 60-61 "Implementation X: Ideal/Actual Map merged-tally / fork-union ... is outside the contract table
engine fragment".  The first cause of all 14 is C-BV-TABLE: `(Carrier Receipts (Of (BitVector 6)) (All))` is refused
at model.c:553 ("only Enum and Product carriers are in the M0 fragment"), so every map from Receipts and every
machine, representation and implementation over it is skipped.  The full belief_memory.metta beyond run at d7a4361
gives byte-identical lines for these 14 rows to the ReceiptLedger excerpt alone.  The document's answers: 7 Checked,
7 Refuted (doc_expected.tsv: doc03 Table 8, l.985, l.994).

## Do 4: gates and mutants (A4)

- `fixtures/bvt_ops.metta` is generated by `make_bvt_fixture.py` from `fixtures/bvt_ops_src.metta` with Ben's
  reference evaluator (metta_eval.py, imported unchanged): every map of the source module (SetBit at bits 0, 2, 3;
  Slice 1-2, 2-3, 0-0; PopCount whole and on a slice; IsZero inside If; BitOr, BitAnd, BitXor on pairs; PopCount
  of BitOr; Eq of two Slices; 15 maps over (BitVector 4), (BitVector 4)^2) gets a Table of the reference values and
  `(CheckImplementation agree-<map> (Grade 1 0))` with Discrete distances, which is Checked exactly when the engine's
  table equals the reference at every input.  Teeth: `agree-or-wrong` (one entry altered) must be Refuted; the Meet
  check is Checked at its exact worst distance 1/5 and Refuted at 99/500 (as a join the worst distance would be 1/10);
  `evens-low` audits Slice 0-0 on a Subset carrier built with IsZero.  The gate also requires the generated file to
  be fresh.
- `fixtures/bvt_negative.metta`: SetBit index 4 on a (BitVector 4), SetBit value 2, Slice 3-4 on a (BitVector 4),
  BitOr of widths 4 and 2, PopCount of a number: each InvalidInput with its reason.  (BitVector 12) (4096 elements)
  enumerated and answered; (BitVector 13) refused, Unsupported, and the CheckUpdates twin names the bound in its
  reason.  A Meet component that is neither (Pullback m t) nor a tolerance name: Unsupported.
- Release: nothing answered (bvt_ops InvalidInput on its #b literals, a beyond-release notation; bvt_negative
  Unsupported, outside the first release).
- `run_bvt_gates.py` checks all of this (34 checks); `run_bvt_mutants.py` builds each mutant of the source in a scratch
  copy and requires the gates to fail: the five the order requires (bit order reversed, width off by one, PopCount
  off by one, BitOr computed as BitAnd, enumeration bound exceeded but still answered) and four more (SetBit on the
  mirrored index, Meet as join, Slice end exclusive, IsZero inverted), plus pairs_ignored (Do 7, ops_contracts.c).  Both are steps of dcalc-run-all
  (wx_bvtable_gates, wx_bvtable_mutants).

## Do 5: ex1 ReceiptLedger beyond, final accounting (A2, A3)

`final_ex1_accounting.tsv` (regenerated on 0816d05, unchanged), from the regenerated e2e outputs: of rows 48-61, **10 equal the
document** (48, 49, 51, 52, 53, 56, 58, 59, 60, 61: 5 Checked, 5 Refuted), **0 differ from the
document**, **4 are not answered**, each with its next cause:
- 50 (MeasureBehavioral Counts), 57 (CheckBehavioral Compacted (Within 1/10)): C-BEH-MERGE, behavioral claims on a
  machine with Merge ports are not on the table engine.
- 54 (ThreeWay), 55 (ThreeWayClean): C-PRODUCT-BOUND, Carrier Triple = (Product Receipts Receipts Receipts) has
  64^3 = 262144 elements, above the 4096 bound.
e2e before/after (`before_after_e2e.txt`): ex1 beyond Checked 12 -> 17, Refuted 4 -> 9, Unsupported 42 -> 32; mg
rows 83-89 stay Unsupported, with the new Pairs reason (review 1, F1; Do 7); every release row and every other
document's counts unchanged.

## Do 7: review 1 fixes (F1, F2)

- **F1, (Pairs P) was ignored.**  The contract engine loaded an Implementation's Ideal, Actual, Audit and distances
  but dropped its `(Pairs P)` field.  So it audited every pair of Audit, while the claim holds only over the pairs
  related by P.  That is how memory_goals rows 83-89 came out answered (row 88's witness is not a near-boundary
  pair).  Fixed in ops_contracts.c (0816d05): CheckImplementation and ThenContracts refuse an Implementation that
  has `(Pairs P)` as Unsupported, with the reason "(Pairs P) restricts the claim to a pair relation, which the
  table engine does not evaluate (it audits all pairs of Audit)".  This does not implement Pairs; implementing it is left for a later order.  Rows
  83-89 are therefore Unsupported, as at the start commit, with this new reason.  Regression: fixture BvtPairs in
  bvt_negative.metta (Actual differs from Ideal on every pair, so ignoring Pairs gives Refuted), a gate row, and
  mutant pairs_ignored, which removes the check and is caught by the gates.  ReceiptLedger rows 48-61 are
  unchanged (no ReceiptLedger Implementation has Pairs).
- **F2, the count of changed outputs was wrong.**  The report said 6.  ex1 belief_memory.metta beyond times out in
  the byte-diff (TIMEOUT on both binaries, so it compared equal), but it does change, as the separate full run
  shows.  The right count is 7 changed outputs.  The byte-diff list below now includes it.

## Do 6: byte-diff start vs head, run-all (A5)

Every tracked .metta file run in release and beyond mode with the start binary (d7a4361) and the head binary
(0816d05): **690 outputs compared, 7 differ, 0 only before, 0 only after.**  One of the 7, bvt_negative.metta release, differs
only because the BvtPairs request was added to that fixture (Do 7) after the start outputs were recorded: the start
binary run on the current fixture gives byte-identical output to the head binary (Unsupported, "library Contracts
is outside the first release").  So 6 outputs are changed by the binary.  ex1 belief_memory.metta beyond hits the
byte-diff's timeout on both binaries, so it compares equal there; run in full with each binary it changes (rows
below).  **In total 7 outputs changed, all beyond release.  No release output changed.**
- `docs/e0/docs/04_omega_memory_goals_part1`, `05_live_memory_part2`, `06_wmtm_worked_example`
  `validation_bundle/memory_goals.metta`, beyond (the same module in three bundles): MotivationGrid rows 83-89 stay
  Unsupported; only the reason changes, from "Audit Carrier or distance Tolerance ... is declared but outside the
  contract table engine fragment" to the Pairs reason of Do 7.  No status changes.
- `docs/e0/docs/03_four_worked_examples/validation_bundles/ex1_belief_memory/belief_memory.metta`, beyond (full run,
  not in the byte-diff): ReceiptLedger rows 48-53 and 56-61 change (12 lines, the same diff as
  in result 1): the 10 rows answered by this task (all equal to document 3), plus rows 50 and 57, which stay Unsupported
  with a new, later reason.  Rows 54, 55 (ThreeWay, ThreeWayClean) are unchanged (Unsupported, Map fork-union).
- `tests/dcalc/examples_e2e/survey/canary/bv_carrier.metta`, beyond: BvId (CheckNow Rid), (CheckUpdates Rid) go from
  Unsupported (BitVector carrier refused) to Checked; the identity machine on a (BitVector n) carrier is correct.
- `tests/dcalc/wx_bvtable/fixtures/bvt_ops.metta`, `bvt_negative.metta`, beyond: new fixtures of this task (Do 4, Do 7).

dcalc-run-all on 0816d05 (sourced toolchain/env.sh): passed all 62 steps.

## Self-check

Order items (projects/mettadinc/orders/2026-12-16-mettadinc-wx-bvtable.md), against head (Do 8 commit, which changes no code; last code commit 0816d05):

| Item | Status | Evidence |
|---|---|---|
| A1 first refusals of rows 48-61 at the start commit | done | step1_ex1_first_refusals.tsv (c210f9a): 14 Unsupported at d7a4361, first cause C-BV-TABLE (model.c:553) |
| A2 no wrong answer; new answers equal document 3; divergences listed | done | final_ex1_accounting.tsv (0816d05): 10 equal doc 3, 0 differ, so no divergence to list |
| A3 each row answered or refused with a named next cause | done | 50, 57 C-BEH-MERGE; 54, 55 C-PRODUCT-BOUND (64^3 > 4096) |
| A4 gates and the 5 required mutants (+4), in run-all | done | run_bvt_gates PASS (34 checks, incl. BvtPairs); run_bvt_mutants 1 control + 10 mutants PASS (incl. pairs_ignored); both run-all steps exit 0 |
| A5 run-all, byte-diff of every tracked .metta in both modes, changes listed | done | 690 outputs: 7 changed, all beyond release, listed in Do 6 (6 in the byte-diff + ex1 belief_memory beyond, which times out there and was run in full; bvt_negative release differs only by the fixture request added in Do 7); 0 release output changed by the binary; run-all on 0816d05 (Do 8 changes no code): all 62 steps passed |
| U1 a row answered by special-casing example names | not the case | added src lines: no ReceiptLedger / belief_memory / Counts / Compacted / AddMerge / MaxMerge / MotivationGrid; one comment uses the word "ledger" for the size of a (BitVector 6) state space |
| U2 an existing answer changes without being listed | not the case | byte-diff: only the 7 listed outputs; e2e before/after: only ex1 rows 48-61 change status; mg 83-89 change only their Unsupported reason |

Standing checks:
- Committed, git status clean: yes (head = Do 8 commit, which changes no code on hive/t-2026-12-16-mettadinc-wx-bvtable in work/bvt-wt). Not pushed: the order says never push.
- Checksums: no checksummed file changed (`git diff d7a4361..HEAD -- docs/e0` is empty). `sha256sum -c` in docs/e0 reports the same 2 pre-existing mismatches as at the start (MILESTONES.md, OPEN_QUESTIONS.md).
- Credit: the new code is ours (marked T-BVTABLE). Semantics and expected values come from Ben's doc03 and the ex1 bundle's metta_eval.py and ex1_oracle.py (cited, imported unchanged by the fixture generator).
- No notes or chat text in the repo: only code, fixtures, tables, scripts and REPORT.md. Lane notes and logs stay in work/tmp/bvt.
- Full test suite run: yes, run-all on 0816d05 (Do 8 adds only regenerated outputs and REPORT.md).
- Numbers from final runs only: byte-diff, run-all, ex1 rerun, gates, mutants and accounting are all on 0816d05.
