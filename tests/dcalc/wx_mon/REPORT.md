# t-2026-12-02-mettadinc-wx-mon (T-MON, step 3): imported / non-Enum monitor contexts, ShiryaevRoberts

## Summary
The order asked for the 8 remaining Monitors rows of Ben's worked examples: ex4 ShiftMonitors rows 30-36 (an imported context carrier One, and a non-Enum Posted context) and wx WMTMReceipts row 24 (Detect with Scheme ShiryaevRoberts). All 8 now get an answer in beyond-release mode, and each answer equals the documents: rows 30-33 are Checked and Valid (32 and 33 Blind, doc03 s6.8 / Table 19); rows 34-36 are Estimated (Toxic: Markouts fires at step 40; Buyers: Fills at 39; Calm: nothing fires), and row 24 is Estimated with the Mixture alarm at receipt 399 (doc06 Table 7, wx_results.json). There are 0 divergences and 0 wrong Checked. Release mode is unchanged: these rows stay Unsupported there.

Review 1 (failed on the missing order mutant, plus three low findings) is addressed. F1: the MonHome fixture now has a second carrier, Inv, declared before Two, and the order's named mutant ctx_binding_wrong_carrier (an imported name bound to another carrier) is in the mutant list; run_monitors catches it. F2-F4: in beyond mode, refusal reasons now name the actual limit (imported non-Enum carrier, Product factor/size/nesting); Ville with MeanTimeToFalseAlarm is InvalidInput; an overflowing MeanTimeToFalseAlarm is refused instead of echoed. Release-mode texts are unchanged. New fixture rows cover each fix. Gates at r1: run_monitors 55 PASS, mutants 19/19 caught, run-all PASS (60/60 steps, rc=0), byte-diff over all 334 tracked .metta files in both modes (668 runs) release 0 files differ, beyond the same 7 files as before plus 4 intended new or changed fixture lines. The 8 row answers are unchanged.

Points for the reviewer: (1) the order points SR to doc03 s6.11, which has no Shiryaev-Roberts text; I implemented the definition doc06 gives in full (s5.4, wx_registry_patch.json, wx_sim.py) rather than blocking. (2) The order's base 210ebdf is an older ancestor; the branch's real base is main 5a07a29, which the before columns use. (3) Two existing fixture files are unchanged but two of their beyond outputs changed as a consequence of the new code (listed under Deviations). (4) One old mutant became equivalent and was replaced. Checks: dcalc-run-all PASS (60/60, rc=0); byte-diff over all 334 tracked .metta files in both modes (668 runs; 303 under docs/e0 and tests plus 31 in docs/review/inputs and lib/dcalc.metta; re-run at r1: 7+0 differing file-mode pairs): release 0 differ, beyond 7 files differ, and every changed line is an intended row (listed below).

## 8-row accounting (beyond mode; release unchanged = Unsupported)
| doc | row | module | request | before (5a07a29) | after | doc reference | match |
|---|---|---|---|---|---|---|---|
| ex4 | 30 | ShiftMonitors | CheckMonitor Markouts (imported ctx One) | Unsupported | Checked, Valid True, Blind False | doc03 Table 19 | yes |
| ex4 | 31 | ShiftMonitors | CheckMonitor Fills (Posted, non-Enum ctx) | Unsupported | Checked, Valid True, Blind False | doc03 Table 19 | yes |
| ex4 | 32 | ShiftMonitors | CheckMonitor FillsToxic (Posted, non-Enum ctx) | Unsupported | Checked, Valid True, Blind True | doc03 Table 19 | yes |
| ex4 | 33 | ShiftMonitors | CheckMonitor MarkoutsBuyers (imported ctx One) | Unsupported | Checked, Valid True, Blind True | doc03 Table 19 | yes |
| ex4 | 34 | ShiftMonitors | Detect on Toxic tape | Unsupported | Estimated: Markouts fires at step 40, 35 obs, EValue 3^27/2^35 | doc03 Table 19 / s6.8 | yes |
| ex4 | 35 | ShiftMonitors | Detect on Buyers tape | Unsupported | Estimated: Fills fires at step 39, EValue ~252.7 | doc03 Table 19 / s6.8 | yes |
| ex4 | 36 | ShiftMonitors | Detect on Calm tape | Unsupported | Estimated: none fires over 4000 steps | doc03 Table 19 / s6.8 | yes |
| wx | 24 | WMTMReceipts | Detect .. (Combine Mixture) (Scheme ShiryaevRoberts) (MeanTimeToFalseAlarm 100000) | Unsupported | Estimated: Mixture fires at receipt 399, log statistic 11.67 | doc06 Table 7, wx_results.json | yes |
(Blind values = doc03 s6.8 l.2715-2717 and Table 19 "two Blind"; confirmed in the regenerated out/ex4_beyond.tsv, out/wx_beyond.tsv and the byte-diff.)

## Per-doc before/after (e2e tables; before = main 5a07a29, after = b7914f0; total/answered/Unsupported/InvalidInput)
| doc | mode | before | after | change |
|---|---|---|---|---|
| ex1 | release | 61/0/61/0 | 61/0/61/0 | identical |
| ex1 | beyond | 61/16/42/3 | 61/16/42/3 | identical |
| ex2 | release | 15/6/9/0 | 15/6/9/0 | identical |
| ex2 | beyond | 15/6/9/0 | 15/6/9/0 | identical |
| ex3 | release | 32/0/32/0 | 32/0/32/0 | identical |
| ex3 | beyond | 32/0/32/0 | 32/0/32/0 | identical |
| ex4 | release | 36/0/36/0 | 36/0/36/0 | identical |
| ex4 | beyond | 36/8/28/0 | 36/15/21/0 | answered +7 |
| ls | release | 37/0/35/2 | 37/0/35/2 | identical |
| ls | beyond | 37/7/28/2 | 37/7/28/2 | identical |
| mg | release | 92/7/85/0 | 92/7/85/0 | identical |
| mg | beyond | 92/31/61/0 | 92/31/61/0 | identical |
| wx | release | 33/0/33/0 | 33/0/33/0 | identical |
| wx | beyond | 33/13/20/0 | 33/14/19/0 | answered +1 |
- VALUE divergences per doc unchanged: doc03 8, doc04 10, doc05 0, doc06 0. 0 wrong Checked.
- Release mode unchanged for all docs.

## Deviations / notes for the reviewer
1. Order base 210ebdf is the 11-28 PR#70 merge (an older ancestor); the branch's merge-base with main is 5a07a29 (PR#73). Before columns use 5a07a29.
2. Order says "SR exactly per doc03 s6.11"; doc03 s6.11 (Proposed registry additions) has no Shiryaev-Roberts text. SR is fully defined in doc06 s5.4 + wx_registry_patch.json + wx_sim.py class SR: R_0 = 0, R_n = (1 + R_{n-1}) L_n per monitor, mean over monitors, alarm at first n with mean >= MeanTimeToFalseAlarm, Combine Mixture required, no reset inside Detect. Implemented per doc06; output equals wx_results.json (Mixture, 399, Replies, 11.67).
3. Existing Monitors fixture .metta files are byte-identical, but two beyond-mode outputs changed: mon_unsup Callmap (CheckMonitor/Detect) now answered via Do1 Body-map call on constants (hand-checked chi2 1/3; Hot fires at step 4, EValue 16); mon_values SR request (no Mixture/MTTFA) now InvalidInput instead of Unsupported. Gate expectations updated (66044e2).
4. Mutant scheme_not_checked retired as equivalent: the registry enum (Ville|ShiryaevRoberts) refuses any other Scheme at admission (InvalidInput, both modes), so the ops_mon Scheme check is unreachable. Replaced by sr_not_recognised; mon_wx pins the admission refusal (Scheme Page).

## Tests
- run_monitors.py: 55 PASS / 0 FAIL at r1 (52 at a2c9e66) (fixtures mon_wx f7be2ea/e0c8774, mon_sr 6a30a0a, mon_prod 0bd2a4e; r1: mon_wx 6503f28/c3dbc03, mon_sr c3dbc03).
- run_monitors_mutants.py: 19/19 caught at r1 (18/18 at a2c9e66; r1 adds ctx_binding_wrong_carrier), MUT_RC=0 (new: ctx_binding_first, sr_threshold_plus_one, sr_r0_one, sr_no_restart, nonfinite_ctx_accepted, sr_not_recognised).
- e2e regen: b7914f0 (pinned backend); diff = exactly the 8 rows (ex4 30-36, wx 24), no other row changed.
- Byte-diff binary: dcalc_bd_wxmon = wt/build/dcalc/dcalc (sha256 8cfb5231...), built 07:39:03; no src file is newer, and src/cetta/tools did not change from e0c8774 to HEAD (later commits only touch tables/README). Reference binary: wxgr dcalc_bd_new_v2r1 (049604e, src+cetta identical to main 5a07a29).
- run-all (a2c9e66; r1 result in 'Review 1 fixes' below): dcalc-run-all PASS, rc=0, 60/60 steps, 0 non-zero exits (runall_wxmon.log, pinned backend, run on b7914f0; HEAD 97ea773 only adds README.md recount). Includes monitors (52 PASS), monitors_mutants (18/18), e2e_fresh PASS (0 of 18 stale), wx_graded(+mutants), families, laws, natarith, maprules (106 rows, 38 mutants).
- byte-diff (a2c9e66): every tracked .metta under docs/e0 and tests (303 files), release and beyond (606 runs), base binary (wx-graded build ee50e4b, same src/ and tools/ as main 5a07a29) against this branch, pinned backend, 900 s per run. Release: 0 files differ. Beyond: 7 files differ, same line counts, 27 changed request lines, all intended:
  - ex4 market_maker.metta: L30-33 Unsupported -> Checked, L34-36 Unsupported -> Estimated (the 7 ex4 rows).
  - wx wmtm_example.metta: L24 Unsupported -> Estimated (the SR row).
  - mon_wx (new): L1-2 -> Checked (imported, Product contexts), L4-5 -> Estimated (SR 17 / 18), L6-7 -> InvalidInput (SR without Mixture, MTTFA 0); L3 (non-finite context) and L8 (Scheme Page) unchanged.
  - mon_sr (new): L1-4 -> Estimated, L5-6 -> InvalidInput.
  - mon_prod (new): L1 -> Checked, L2-3 -> Estimated; L4 (posted context outside A x B) stays Unsupported with the new precise reason.
  - mon_unsup (existing file, unchanged): L1 -> Checked, L2 -> Estimated (Deviation 3).
  - mon_values (existing file, unchanged): L8 SR without Mixture/MTTFA -> InvalidInput (Deviation 3).

## Run-all note
- One run-all (runall_wxmon.sh, pinned backend, runall_wxmon.lock) started 08:15:29 on b7914f0; later commit 97ea773 = README.md text only (no code, tables or fixtures).
- Byte-diff reference binary: wxgr/dcalc_bd_new_v2r1 built at 049604e; src/ and cetta identical to 5a07a29. Copy used by the byte-diff: dcalc_ref_base (sha256 02735751..., identical to dcalc_bd_new_v2r1, checked 09:29).

## Actual values (direct beyond run on HEAD binary, 09:06)
- ex4 34 (ToxicTape): Fired Markouts, Step 40
- ex4 35 (BuyersTape): Fired Fills, Step 39
- ex4 36 (CalmTape): Fired None, Step None
- wx 24: Fired Mixture, Step 399 (doc06: first alarm at receipt 399)
- Run-all: RUNALL rc=0, 0 nonzero step exits, monitors_mutants PASS, e2e_fresh PASS (0 of 18 stale).

## Review 1 fixes (review-1 failed 10:42, reviewer.claude)
- F1 (required): MonHome in mon_wx now declares a second carrier, Inv (Enum p q r), before Two, so a name-insensitive binding is no longer equivalent on it. Added the order's named mutant ctx_binding_wrong_carrier (binding.c dc_universe_decl returns the first declaration of the head in the imported module, whatever its name); run_monitors.py now FAILs under it (2 FAIL lines), and ctx_binding_first is still caught (3 FAIL). Commit 6503f28.
- F2 (low): precise refusal reasons in beyond mode (release text unchanged): an imported carrier that is not Enum is refused as "the imported context carrier X is not an enumerated carrier"; an imported Product as "an imported Product; only local Products of Enum carriers are executed"; a Product with a non-Enum factor (nested Product or non-finite carrier) names that; a Product of more than 64 contexts and one of more than 4 factors name their limits. mon_prod's Q expectation updated to the new text.
- F3 (low): beyond mode, Scheme Ville with MeanTimeToFalseAlarm is InvalidInput ("MeanTimeToFalseAlarm is a field of Scheme ShiryaevRoberts; Scheme Ville takes (Level p)"); release keeps its Unsupported text.
- F4 (low): a MeanTimeToFalseAlarm that overflows (strtol ERANGE) is refused as InvalidInput instead of being echoed as 9223372036854775807.
- Byte-diff scope: see the checkpoint of 09:42: all 334 tracked .metta files (303 under docs/e0 and tests, plus 31: docs/review/inputs 30 and lib/dcalc.metta).
- Gates after the fixes: run_monitors 55 PASS (f3gate 11:00); run_monitors_mutants 19/19 caught, MUT_RC=0, re-run inside run-all at c3dbc03 after the new fixture rows. Run-all: dcalc-run-all PASS at c3dbc03 (60/60 steps, rc=0, 0 non-zero exits; monitors_mutants and e2e_fresh PASS; e2e regen at c3dbc03 changed no committed table). Byte-diff at c3dbc03: all 334 tracked .metta files, both modes, 668 runs (303 under docs/e0 and tests: 606 runs, 7 files differ, all beyond; 31 in docs/review/inputs and lib/dcalc.metta: 62 runs, 0 differ). Release: 0 files differ. The differing file set is the same as at a2c9e66, and the ex4 and wx beyond outputs are byte-identical to a2c9e66, so the 8 row answers are unchanged. Compared with a2c9e66 there are 4 new changed lines, all intended: mon_prod L5 Qm (still Unsupported, F2 reason text), mon_wx L8 ImpInf (new row, Unsupported, F2 imported non-Enum reason), mon_sr L8 Ville+MeanTimeToFalseAlarm (new row, InvalidInput, F3), mon_sr L9 20-digit MeanTimeToFalseAlarm (new row, InvalidInput, F4).
