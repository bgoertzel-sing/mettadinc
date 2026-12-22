# wx_weakest: T-EX1-WEAKEST (t-2026-12-22-mettadinc-wx-ex1-weakest)

Greedy search and the Radius defect kind in WeakestWithin, and
`(Representatives (Choose (Output D Representatives)))` in InduceApprox, all beyond release only.
Semantics: `docs/WEAKEST_GREEDY_RADIUS.md`.

- `run_weakest.py`: the gates (canary both modes, no proof backend, ex1 rows 37/43/44 against doc03 with
  independent Python replays: oracle `greedy()` on the kernel, Radius cover/classes/defect, the refuted CNF
  rebuilt and hashed). Needs the pinned proof backend.
- `run_weakest_mutants.py`: control plus 6 mutants, each must fail named gate lines.
- `weaklib.py`: S-expression reader and the replays.
- `fixtures/weakest_canary.metta`: the hand-built canary (expected answers in its header).
- `bytediff.py`, `before_after.py`: copied unchanged from `wx_residue/`; outputs `bytediff_metta.tsv`,
  `before_after_e2e.txt`.
- `logs/`: gate, mutant and run-all logs of this task.

All are run by `tools/dcalc-run-all.sh` (steps `wx_weakest_gates`, `wx_weakest_mutants`).
