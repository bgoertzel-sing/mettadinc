# mg_lowering: T-MG-LOWERING (t-2026-12-20-mettadinc-wx-mg-lowering, MeTTaDinC step 16)

Lowers 25 doc04 rows beyond release only. Base main 68c5a15, which contains c189a58. The lowering is described in
docs/MG-LOWERING.md.

- `step1_rows.tsv`: the 25 rows and their refusals at the start (beyond mode, from examples_e2e/out/mg_beyond.tsv at 68c5a15).
- `run_mg_lowering.py`: gates, exit 0 iff all PASS.
  - `fixtures/mg_canary.metta`: a 9-state hand-computed canary covering And/Not Body maps, Bool Encode maps and a
    Families-parameterised Nat map. 8 CheckNow rows and 4 partitions; in release mode every row is Unsupported.
  - `fixtures/mg_release.metta`: a library-free module. L1, L2 and L3 are each Unsupported in release and Checked
    beyond release.
  - The 25 doc04 rows against `examples_e2e/doc_expected.tsv`. Mg 24 is checked to stop only at the M2 state cap.
  - The 7 side-effect rows (27, 34-36 match doc04; 37, 39 and 42 are at the state cap).
  - Every other mg row, in both modes: status and reason unchanged against `fixtures/mg_{beyond,release}_start.tsv`,
    the start tables.
- `run_mg_lowering_mutants.py`: a control and 6 mutants (And->Or, Not dropped, wrong parameter binding in families.c,
  Bool polarity flip, release admits L1/L3, release admits L2). Each must fail its named gate lines.
- `gates.out`, `mutants.out`: the committed outputs.
- `before_after.py`, `bytediff.py`: copies of the wx_residue ones. `before_after_e2e.txt` and `bytediff_metta.tsv` are
  their outputs; the start binary is built from 68c5a15's model.c, the only source file this task changes.
- `runall_summary.txt`: the dcalc-run-all summary at head.
