# WX-CHECKINTERP (t-2026-12-18-mettadinc-wx-checkinterp): CheckInterpretation on the table engine

Worked examples step 11 (survey row 11, cause C-CHECKINTERP-NOHANDLER, mg rows 70-77). Semantics, and every rule
marked "ours" with its reason: `docs/CHECKINTERP.md`.

- `step1_first_refusal.tsv`: at the start commit 0c321ce, both modes, rows 70-77 (part A) and the row that answers
  each consumer machine they need (part B). Beyond: every row "request CheckInterpretation is outside the M0 fragment";
  BenFirstGoal and AntiNagGoal "outside the M2 fragment" (their observers are Body maps using And / Not).
- Path (src): `ops_dispatch.c` sends CheckInterpretation to `dc_req_table_interp` (`ops_interp.c`) in beyond-release
  mode only, for a Crisp module that reaches the table branch. Release mode is unchanged. It calls nothing of the
  symbolic engine and names no consumer, machine, map or port. `upstream/cetta/0019` builds it in the embedded runtime.
- `fixtures/ci_gates.metta`: 17 hand-answered requests on a 4-record lamp module (no doc04 names).
- `run_checkinterp.py`: gates (fixture both modes; mg 70-77 both modes, with the check that every answered row's
  consumer machines answer; Nosym; Names). `run_checkinterp_mutants.py`: control + mutants, each caught by named gate
  lines. Both run in `tools/dcalc-run-all.sh` (wx_checkinterp_gates, wx_checkinterp_mutants).
