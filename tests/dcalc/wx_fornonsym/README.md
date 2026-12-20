# wx_fornonsym (t-2026-12-19-mettadinc-wx-for-nonsym, worked examples step 15)

Symbolic `(For $v C)` over non-symbol carriers, built beyond release only. See docs/FOR_SYMBOLIC.md.

- `for_rows_at_start.tsv`: step 1. These are the 22 rows (ls 18, wx 4) whose first refusal at the start commit c189a58 was the Families For refusal in beyond mode, with each row's carrier.
- `run_fornonsym.py`: the gates (canary, release fixture, stop-lines, document rows in both modes, witness replay by ls_eval, names).
- `run_fornonsym_mutants.py`: a control and 9 mutants. Each mutant must fail named gate lines.
- `replay_witness.py`: the independent witness replay with the doc05 bundle's `ls_eval.py`. A stub stands in for cvc5, which is not installed here, and is never reached on concrete values.
- `accounting.tsv`: the final answer and next cause for every row of step 1.
- `before_after_e2e.txt`, `bytediff_metta.tsv`, `runall_summary.txt`, `logs/`: the outputs of step 5 and the logs of the gate and mutant runs.
