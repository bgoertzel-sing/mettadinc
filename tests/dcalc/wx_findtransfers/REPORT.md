# WX-FINDTRANSFERS (t-2026-12-16-mettadinc-wx-findtransfers): FindTransfers and TransportSkill, ex3 rows 5, 20, 21

Goal 2026-11-30-mettadinc-worked-examples, step 4c. Start commit: mettadinc main ac43a03 (merge of PR #76, which
contains step 4b's 95197a5; same tree). Review range: ac43a03..HEAD of branch hive/t-2026-12-16-mettadinc-wx-findtransfers.

## What changed
- `src/dcalc/ops_transfers.c`: two requests on the transfer table engine, beyond release only (the Transfers library is
  opt-in and evaluated only with --beyond-release), result shapes ours:
  - `(FindTransfers S T (Candidates (phi iota)...) (Within d)? (Metric M)?)`: each candidate is checked as the Transfer
    (Source S) (Target T) (StatePullback phi) (MethodPushforward iota) would be by CheckTransfer (total maps, observers of T
    preserved, defect <= d, default 0). Always Checked: Value lists the exact candidates (Candidate ... (Defect d)), their
    Count and Of; Evidence lists every other candidate under Excluded with one defect certificate (NotTotal with the first
    unmapped state or method, an observer witness, or the CheckTransfer maximum-defect witness). An empty result is
    Checked with Count 0: doc03 gives a search no refutation reading (order Do 2).
  - `(TransportSkill X pi)`: X is a Transfer name (checked here, must be exact) or (Output D Transfer) for a Checked
    CheckTransfer or ComposeTransfers Derive with defect 0 (a nonzero-defect premise is Unsupported). The transported skill
    is pi'(y) = iota(pi(phi y)); Checked only if r_T(y, pi'(y)) = r_S(phi y, pi(phi y)) at every target state, checked state
    by state (doc03 s5.13: "certifies that the transported skill earns at every target state what the source skill earns at
    the pulled-back state"). When source and target share their carriers, Value also lists the states where pi' differs
    from pi (Changed), as doc03 s5.8 reports.
  - Finite and enumerable only: carriers must be enumerated by the table engine (tr_sys), and any map value outside the
    engine fragment makes the whole request Unsupported (the existing tr_frag rule), never a partial answer.
- `src/dcalc/ops_dispatch.c`: the two heads route to the Transfers handler (same opt-in gate as CheckTransfer).
- `tests/dcalc/m6/replay_m6.py`: independent recomputation of both requests (own reader and evaluator); the old rule that
  rejected any verdict on these heads as forged is replaced by the recomputation.

## Do 1: first refusals at the start commit
`step1_ex3_first_refusals.tsv` (account_ex3.py over run_e2e.py output at ac43a03, beyond mode, pinned backend; the 14 e2e
tables were byte-identical to the committed examples_e2e/out): 21 answered, all equal to document 3; 3 C-REQ-NOT-IMPL
(row 5 CandidatesCA: "request FindTransfers is outside the M0 fragment"; rows 20 SkillRoundTrip and 21 UpRoundTrip:
"request TransportSkill is outside the M0 fragment"); 7 C-KERNEL-GRADED (rows 14-19, 28); 1 C-GAUGEFROM (row 13).

## Rows 5, 20, 21 (A3)
All three now answer, equal to doc03 Table 14 (l.2042, 2051-2056) and s5.5/s5.8:
- Row 5 CandidatesCA: Checked, Count 4 of 8: (r90-cell r270-dir), (r270-cell r90-dir), (md-cell md-dir), (ma-cell ma-dir),
  each defect 0 ("r90, r270, md, ma"). The other four (same, r180, mv, mh) are excluded as NotTotal: their state pullback
  sends A's free cell (0, 1) to a pillar cell of C, so they are not transfers of these systems at all.
- Row 20 SkillRoundTrip: Checked; greedy-A comes back changed at 5 of 21 cells, (0,1) (1,1) (2,2) (3,1) (4,1), and the
  same-state reward differs at 0 cells ("5 of 21 cells changed; rewards equal ... at the same cells").
- Row 21 UpRoundTrip: Checked; always-up comes back as always-down (21 of 21 changed) and the same-state reward differs at
  12 cells ("21 of 21 cells changed (always down); same-cell rewards differ at 12 cells").
- The values also match the bundle's oracle (ex3_oracle.py checks "FindTransfers C A: the exact candidates" =
  r90, r270, md, ma and "round-trip skill: cells where it changed").

## Do 3: gates and mutants
- New fixture `tests/dcalc/m6/fixtures/wxf_find.metta` (module WxfFind, 3 states x 2 methods, Table maps). T is S read
  through the 3-cycle on states and the swap on methods. Beyond-release statuses (run_m6_gates CASES): 7 Checked, then
  4 InvalidInput and 1 Unsupported:
  - Found: 1 of 5 candidates exact (cyc swap); excluded: (same-st same-act) and (cyc same-act) (non-commuting squares, defect
    witness), (cyc-inv swap) (defect witness), (leak swap) (NotTotal at r: a transfer missing a state).
  - FoundNone: an empty search, Checked with Count 0 (not Refuted).
  - FoundWithin: ExpectedReward, Within 1: both candidates listed, (cyc same-act) with Defect 1.
  - Moved / MovedOutput (bare Transfer / (Output GoodChecked Transfer)): p x, q y, r y; Changed at r; same-state reward
    differs at p and r. MovedRound (S -> T -> S, identity): unchanged, Count 0. MovedToU (different state carrier): no
    Changed or SameStateReward block.
  - Negatives: transport along the non-commuting NoSquare (InvalidInput, not exact); along a Refuted premise
    (InvalidInput); a skill with no value at a pulled-back state (InvalidInput); a malformed candidate (InvalidInput); a
    premise Checked only within defect 1 (Unsupported: the certified equality needs an exact transfer).
  - Release mode: all 12 rows Unsupported (gate row "release mode: every answer Unsupported").
- `run_m6_gates.py`: the skill_share expected statuses for rows 5, 20, 21 are now Checked, and the wxf_find case is added.
  No existing fixture changed (`git diff ac43a03 HEAD --stat -- '*.metta'`: only the new wxf_find.metta).
- `replay_m6.py` recomputes every FindTransfers / TransportSkill row (candidate list, Count/Of, each exclusion certificate;
  the transported table, Changed and SameStateReward), and the gate's canaries (Checked->Refuted, Defect changed) are
  rejected for the new rows.

## Do 4: e2e regeneration, per-document before/after, ex3 accounting
- e2e tables regenerated with the HEAD binary and the pinned proof backend (run_e2e.py, make_tables.py);
  `before_after_e2e.txt`: across all 7 documents x 2 modes exactly 3 rows changed, all ex3 beyond: 5 CandidatesCA,
  20 SkillRoundTrip, 21 UpRoundTrip, each Unsupported -> Checked, equal to document 3. ex3 beyond: Checked 13 -> 16,
  Unsupported 11 -> 8. Every other document/mode count is identical.
- `final_ex3_accounting.tsv` (32 rows): 24 answered and equal to document 3; 7 stopped C-KERNEL-GRADED (rows 14-19, 28);
  1 stopped C-GAUGEFROM (row 13). No divergence, no C-REQ-NOT-IMPL left.
- check_e2e_fresh.py on the Do 4 tree: "e2e_fresh: PASS (0 of 18 committed files stale)". Committed as 9ecc3da.
- Mutants on d584dc3 (`run_wxf_mutants.py`, log `mutants_d584dc3.log`): 10 cases, 1 control + 9 mutants, all PASS: the
  control passes the gates and each mutant is caught (missing_state_accepted, non_commuting_accepted, square_leg_ignored,
  wrong_map_transport, wrong_map_unguarded, empty_search_refuted, inexact_premise_transported, changed_vs_pulled,
  same_reward_pulled).

## Do 5: run-all and byte-diff of every tracked .metta, both modes
Byte-diff: start binary (ac43a03) against the final head binary (09c21e1) on all 342 tracked .metta files, release and beyond-release modes, so 684 outputs. 2 outputs changed, both intended, 0 appeared only before, 0 only after. (The raw run-all #2 diff showed 3; the third, ex1 belief_memory beyond, was a TIMEOUT and is identical when rerun alone, see below.)
- ex3 skill_share, beyond: CandidatesCA, SkillRoundTrip and UpRoundTrip go from Unsupported to Checked (rows 5, 20, 21). This change was intended.
- tests/dcalc/m6/fixtures/wxf_find.metta, beyond: this is the new fixture. The start binary returns Unsupported for every query. The head binary returns 7 Checked, 4 InvalidInput (the refusal probes) and 1 Unsupported.
- ex1 belief_memory, beyond: no change. In run-all #2 it hit the 300 s per-file cap under load (TIMEOUT). Rerun alone on the 09c21e1 binary with a 1500 s cap: rc 0 in 368 s. Wrapped in the byte-diff format, the output is byte-identical to the start (ac43a03) output, and identical to a rerun on 9ecc3da (rc 0, 443 s). Scripts and outputs: work/tmp/wxf/bd_rerun2.sh, bm_final.out, bm_cmp.sh.
Release mode: no changes.
Also, 9ecc3da (Do 4) against 09c21e1: 0 of 684 outputs changed, so the Do 5 brace fix changes no output (belief_memory beyond was TIMEOUT in both of those runs; its reruns alone are compared above).

run-all:
First run-all, on 9ecc3da: 60 steps, 2 failed (rc 1, finished 03:15).
- cetta_smoke, exit 2: "fatal: repository 'cetta' does not exist". The worktree's cetta submodule had never been initialised, so this is an environment problem, not a code problem. m5_weakbarbed skipped for the same reason (it needs the CeTTa build). I cloned the pinned commit 4c285a9 locally, and `git submodule status` now shows 4c285a97 cetta.
- wx_transfer_mutants, exit 1: the within_field_dropped mutant could not be applied because its patch text matched 2 places. My FindTransfers line (ops_transfers.c:707) was a character-for-character copy of the D1 line that the mutant patches. Fix: I put braces around my line. This changes no behaviour. After rebuilding, the spot outputs (ex3 skill_share and wxf_find, both modes) are byte-identical to the 9ecc3da outputs.
- After the fix, run_wx_transfer_mutants passes: 16 of 16 (the control plus 15 mutants). within_field_dropped is caught again by run_m6_gates, which exits 1 with 4 FAIL lines and the required within_er.
- run_wxf_mutants on the fixed build: PASS, 10 of 10 cases (the control plus 9 mutants). (My 03:41 progress note said "9 of 11"; the total is 10, not 11.)
- The fix is committed as 09c21e1 (src/dcalc/ops_transfers.c only, 1 line changed, no behaviour change). run-all #2 started on 09c21e1 at 03:42:56.
- run-all #2, on the final head 09c21e1 (03:42:56 to 04:54:26): dcalc-run-all PASS. All 60 steps exit 0, including cetta_smoke (726 s, cetta submodule at the pinned 4c285a9), m5_weakbarbed (runs, not skipped), wx_transfer_mutants, and e2e_fresh. Log: work/tmp/wxf/runall2.log (not committed).
- run-all has no step for run_wxf_mutants (tests/dcalc/wx_findtransfers/run_wxf_mutants.py), so I ran it on its own on the 09c21e1 binary: 10 of 10 PASS (see above). Adding it as a run-all step is a possible follow-up and is not done here.
