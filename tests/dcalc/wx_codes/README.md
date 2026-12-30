# wx_codes: T-EX1-FEWEST (t-2026-12-29-mettadinc-ex1-fewest-codes)

WeakestWithin with `(Objective Codes)` (fewest codes, a coloring of the conflict graph) and with `(Family F)` over a
declared EncodingFamily, beyond release only. Semantics: `docs/WEAKEST_CODES.md`.

- `run_codes.py`: the gates. Canary in both modes (each optimum against a brute force over every partition or every
  family member; 40 random 7-state tables against brute force; a case where fewest codes and largest weakness disagree; certificates replayed: the clique checked pair
  by pair, the refuted CNF rebuilt and hashed); no proof backend; solver only (Conditional, canary RingCodes and ex1 Fewest);
  wrong solver or checker pins (Unsupported); the seven ex1 rows 20, 21, 34, 35, 36, 38, 42 against
  doc03 with distance tables recomputed from the model in `codeslib.py`. Needs the pinned proof backend.
- `run_codes_mutants.py`: control plus 9 mutants, each must fail named gate lines.
- `codeslib.py`: the replays and the ex1 model (no numpy).
- `fixtures/gen_canary.py` writes `fixtures/codes_canary.metta` (expected answers in its header).
- `logs/`: gate, mutant, e2e, byte-diff and run-all logs of this task.

All are run by `tools/dcalc-run-all.sh` (steps `wx_codes_gates`, `wx_codes_mutants`).
