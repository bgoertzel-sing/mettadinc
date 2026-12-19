# wx_importscope: worked examples step 12 (IMPORT-NAMECLASH)

Task t-2026-12-18-mettadinc-wx-import-nameclash. Name scoping for `(Import M (Only ..))`, beyond release only; the rule
and the lines of Ben's documents it rests on are in `docs/IMPORT-SCOPE.md`. Code: `src/dcalc/families.c` (imp_deps,
imp_rename, imp_order, imp_twins).

- `run_importscope.py`: gates. `fixtures/is_gates.metta` G1-G7 in beyond mode (G7: review 1 F1, two imports with same-named declarations) (hand answers), the same requests in
  release mode as at the start commit 4061bc5, doc05 ls rows 21-25 in both modes, and a names check (no declaration
  name of LiveArbitration or ClaimArbitration as a string literal in families.c).
- `run_importscope_mutants.py`: a control and 8 mutants of families.c, each of which must fail named gate lines
  (import_overrides_local, local_overrides_import, fires_in_release, atom_renamed, qualified_name_unchecked,
  no_home_order, import_dup_reuses_first, twins_unchecked).
- `bytediff.py`: every tracked .metta file in both modes, start binary vs this branch (`bytediff_metta.tsv`).
  It runs about 1450 engine calls one after another; expect 15 minutes or more on a loaded host.
- `before_after.py`: per-document e2e before/after table (`before_after_e2e.txt`).
- `runall_summary.txt`: the summary of the final tools/dcalc-run-all.sh run.

Rows with this cause, and their next cause: `tests/dcalc/examples_e2e/survey/import_nameclash_rows.md`.
