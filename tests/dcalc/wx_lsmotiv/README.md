# wx_lsmotiv: worked examples step 21 (T-LS-MOTIVATION)

Symbolic CheckBlockPartition and graded CheckImplementation over real states, beyond release only. Semantics: docs/LS_MOTIVATION.md.

- OBLIGATIONS.md: the obligations of ls 26-30, written before the code (Do 1).
- run_lsmotiv.py: the gates. fixtures/lm_canary.metta has the hand-derived answers, fixtures/lm_release.metta reaches the For refusal in release mode.
- replay.py: replays Refuted witnesses with Ben's ls_eval.py. cvc5 is not installed here, so the values of the two finite parameter carriers are written in by hand and each is checked for membership.
- fm2_diff.c: the second elimination routine against step 15's on random systems.
- run_lsmotiv_mutants.py: a control and 17 mutants. logs/mutants.out is its committed output.
- before_after.py, before_after_e2e.txt: the example tables at the start commit c781b5c and here.
- bytediff.py, bytediff_metta.tsv: every tracked .metta file, start commit against this branch, both modes.
- logs/runall_summary.log: the dcalc-run-all summary at the final code.
