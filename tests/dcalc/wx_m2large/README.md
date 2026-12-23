# wx_m2large: T-M2-LARGE (t-2026-12-23-mettadinc-wx-m2-large)

The M2 table engine for machines above 256 states (up to 1024), beyond release only, for graded
representation claims and MinimizeForQueries. Semantics, cap and cost: `docs/M2_LARGE.md`.

- `make_fixtures.py`: writes `fixtures/ctr_<n>.metta` (n = 300, 1024, 1025), a saturating counter with
  hand-computed answers (its docstring).
- `run_m2large.py`: the gates on those fixtures, both modes: witnesses replayed in Python, cap 1024 admitted and
  1025 refused, release still refuses above 256, peak memory at most 2 GiB per run.
- `run_m2large_mg.py`: the ten doc04 rows (mg 24, 25, 30, 32, 37-42) against an independent Python model of
  EvidenceMemory (Moore partition refinement, no dcalc code): partitions, kernels and witnesses compared in full.
- `run_m2large_mutants.py`: control plus 5 mutants, each must fail named gate lines.
- `bytediff.py`, `before_after.py`: copied from `wx_weakest/` (logic unchanged); outputs `bytediff_metta.tsv`,
  `before_after_e2e.txt`.
- `logs/`: gate, mutant and run-all logs of this task.

`../mg_lowering/run_mg_lowering.py` also gates the status and class count of those rows, both modes.
`tools/dcalc-run-all.sh` runs steps `wx_m2large_gates`, `wx_m2large_mg` and `wx_m2large_mutants`.
