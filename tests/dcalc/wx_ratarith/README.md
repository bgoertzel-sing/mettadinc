# WX-RATARITH (t-2026-12-17-mettadinc-wx-ratarith): RationalArith admitted beyond release

Worked examples step 9 (survey row 9, cause C-LIB-RATIONALARITH, ls rows 21-24).

- `step1_first_refusal.tsv`: ls rows 21-24 at the start commit 3cc61aa, both modes: Unsupported
  "library RationalArith is outside the first release".
- Admission (src): `admit.c` M4_LIBS lists RationalArith (beyond release only; the registry's `first_release` is
  unchanged); `model.c` sets `m->ratarith` on a `(Use RationalArith)` module in beyond mode only. In such a module
  `eval_ratar` evaluates Le, Lt, Min, Max (doc05 s7.1 l.1996, library table l.2914; registry primitives) and the Core
  Add, Sub, Mul, Div on exact rationals: integers or `(Rat p q)`, compared by `dc_rat_cmp` (128-bit cross products),
  never floating point; results canonical as the implementation guide l.636 says (positive denominator, reduced,
  normalised zero; an integer value prints as the integer). `(Rat p q)` carrier elements of such a module are
  stored canonical, so `(Rat 2 4)` and `(Rat 1 2)` are one element.
- Ours (shapes the documents do not fix): `(Rat p q)` with q < 0 is normalised (sign in the numerator);
  `(Div a 0)` and `(Rat p 0)` have no value and are refused as InvalidInput naming the cause (the map is not total);
  overflow of the 64-bit canonical form is refused as an admission error, never rounded.
- `run_ratarith.py`: gates (values both modes on `fixtures/rat_values.metta`, registry/M4_LIBS agreement, ls 21-24
  never Checked). `run_ratarith_mutants.py`: a control and 11 mutants (float fallback in Le/Lt/Min/Max,
  non-normalised literal and carrier element, division by zero and zero denominator answered, M4_LIBS without the
  library, the registry without it, the library put into release 1). Both run in `tools/dcalc-run-all.sh`.
- `probes/probe_ls_import.sh`: on an EDITED COPY of live_memory.metta (answers not valid), exposes the cause behind
  the next refusal of ls 21-24 (see `final_accounting.tsv`).
- `before_after.py`: per-document before/after e2e table (copied from wx_dproc, unchanged logic).
