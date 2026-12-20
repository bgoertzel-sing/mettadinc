# wx_residue (worked examples step 14, T-RESIDUE)

unsupported_at_start.tsv: every row whose beyond-mode status is Unsupported at the start commit 9db0c33, read from the committed tables tests/dcalc/examples_e2e/out/*_beyond.tsv (row = 1-based data row of that table, as in the doc0N tables). first_refusal = the reason column. 107 rows: ex1 31, ex3 8, ls 19, mg 45, wx 4; ex2 and ex4 have none.

Step 2, `(Refine .. (Until (Steps k)))` beyond release (`docs/UNTIL_STEPS.md`):
- `run_until.py`: gates. `fixtures/until_canary.metta` (a 6-state machine with hand-computed P_k, witnesses and bad k) and `fixtures/until_canary_var.metta`, run in both modes. Also an ex1 oracle fixture, built at run time from the BeliefMemory module plus extra Derives: P_0..P_7 class counts, the P_1/P_2/P_3 update witnesses and the ledger, all as in `ex1_results.json`. Then ex1 in both modes against the start tables `fixtures/ex1_{beyond,release}_start.tsv` (copies of `examples_e2e/out` at 9db0c33): in beyond mode only rows 6 and 7 change, and release mode does not change.
- `run_until_mutants.py`: a control and 6 mutants of ops_refine.c, ops_induce.c and admit.c, each of which must fail named gate lines.

Step 3, plain same-file imports beyond release (`docs/PLAIN_IMPORTS.md`):
- `run_plainimport.py`: gates. `fixtures/plain_import_canary.metta` in both modes (hand answers in beyond mode, the start answers in release mode), and the doc03 ex1 GentleMemory rows 22-44 against doc03 Tables 5 and 8, with the divergences and the not-stated rows listed in the script.

Step 4: `make_residue.py` writes `tests/dcalc/examples_e2e/RESIDUE.md` from the head tables.
Step 5: `before_after.py` and `bytediff.py` are copies of the wx_stats ones (t-2026-12-19-mettadinc-wx-stats); `before_after_e2e.txt`, `bytediff_metta.tsv` and `runall_summary.txt` are their outputs.
