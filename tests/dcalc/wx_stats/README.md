# WX-STATS (t-2026-12-19-mettadinc-wx-stats): Statistics library and CheckStatistic, beyond release

Worked examples step 13 (T-STATS; causes C-LIB-STATISTICS, C-STAT-NOIMPL). Rules: docs/STATISTICS.md.

- Step 1 list: `tests/dcalc/examples_e2e/survey/stats_rows.md`. At 241d7be, 37 rows (ls 18, wx 19) have
  C-LIB-STATISTICS as their first refusal in beyond mode.
- Admission (src): `admit.c` M4_LIBS lists Statistics (beyond release only; `first_release` is unchanged).
  `api.c dc_eval_request` routes `(CheckStatistic ..)` in beyond mode, after binding, admission and the
  Only-redeclared check, to `ops_stats.c dc_req_statistic`. That function reads the module source; the Families
  elaborator, which refuses (For $v C) over an infinite carrier, is not involved. Every other request is unchanged.
- `ops_stats.c`: the obligations of doc05 Definition 3.1 (closed and step per action entry, read per query,
  closed and merge per merge entry; a missing Step/Read/MergeStep is InvalidInput). Each obligation is decided
  by exact linear rational arithmetic (Bool/symbol enumeration, DPLL over comparisons, Fourier-Motzkin over
  DcQ). All unsat gives Conditional on `(TrustedBackend dcalc-lra stats-1 FourierMotzkin)`. A model gives
  Refuted only after a replay by substitution. Lift follows Proposition 4.3, with the premise checked on
  declarations, never on names.
- `fixtures/stats_canary.metta`: known-answer canaries (exact witnesses 7, 1/2, 1/3; step, closure and threshold
  errors; missing Step; nonlinear; unimplemented Method; Parallel and BoundedSets modules).
- `run_stats.py`: the gates (canary in both modes, the doc05/doc06 rows in both modes, registry/M4_LIBS
  agreement, no floating point). `run_stats_mutants.py`: a control and 9 mutants. Both run in
  `tools/dcalc-run-all.sh`.
- `before_after_e2e.txt`: per-document before/after e2e table (step 5).
