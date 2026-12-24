# dcalc-run-all speed-up (t-2026-12-24-mettadinc-runall-speed)

Test tooling only: no file under `src/dcalc` changes, no section, row or time limit is removed.

- `tools/dcalc-run-all.sh`: same section list.  Default = the new way.  **Old way: `DCALC_RUNALL_OLD=1`** (every section in list
  order, one at a time, no cache).
- `tools/dcalc_sched.py`: two lanes.  Mutant sections and a few heavy gate sections are queued; the second lane starts on them
  after the build, the main lane runs the rest in list order and then helps empty the queue.  Of the sections queued so far, the
  one with the longest recorded wall time (`peaks.tsv`, third column; 600 s if not listed) starts first, so that no long
  section is left running alone at the end; this affects only the order, never a result.  Output of queued sections is
  printed at the end.  A queued section with a non-zero exit, or with no result, fails the run.  Memory rule (cos answer 1,
  2026-12-24): a section starts only if, after subtracting its known peak (`peaks.tsv`, max RSS of the step 21 run, or of the new-way run on merge 5fc8a86 for the sections added since; 700 MB
  if not listed) and the peaks of the sections already running, 1.5 GB of the container and 2.5 GB of the host stay
  available (container = memory.max - memory.current + inactive_file + active_file), and never while the container is
  under 1.0 GB.  Sections run with oom_score_adj 500, so the kernel stops one of ours first.  A section that exits nonzero
  while the container's oom_kill count rose is a failure, reported and rerun (at most 2 reruns), never skipped.
- `tools/dcalc_cc.py`: compiler cache for the mutant builds (`CC` of the queued sections).  A mutant compiles only the files whose
  preprocessed text it changes.
- `tools/dcalc_rescache.py`: result cache, used in three places for whole dcalc runs (`examples_e2e/run_e2e.py`,
  `wx_residue/run_until.py`, `wx_residue/run_plainimport.py`: the same ex1 run) and in `m6/run_m6_gates.py` for `replay_m6.py` (same
  script and same two files, same verdict).
- Both caches live in `build/dcalc-cache`, which every run deletes and starts empty, so nothing carries over from an earlier run.

## Why sections may overlap

Every mutant section builds under its own `build/<name>_mutants` directory and points its gate script at that binary.  Gate scripts
write under the binary's directory, under `DCALC_OUT` (set per mutant by the m6 users) or in a fresh temporary directory, except
`run_dproc_gates.py` (`build/wx_dproc`) and `run_sym_gates.py` (`build/sym_gate_proofs`): there the gate and mutant sections
are kept apart (`AFTER` in `dcalc_sched.py`).  `run_families.py` writes `build/families_ex2_*.out` only in its ex2 part, which the
mutant section skips.  A new mutant section must follow the same rule or get an `AFTER` entry.

`m6_gates` and `negative_suite` are queued too, so that the second lane has work right after the build.  `run_m6_gates.py` writes
only under `build/dcalc/out-m6` (its mutant sections set another `DCALC_OUT`) and `run_negative.py` only in a temporary directory
and `build/negative-table.md`, which no other section reads.

## Tests

- `test_cache.py` (A4, U2): another binary, compiler, flag, header, module, bundle file, argument or backend file never gets an old entry.
- `test_sched.py`: queued failures, dead lanes and no memory all fail the run; the longest queued section starts first.
- `run_a3.py` (A3): a broken engine and a surviving mutant fail the new run-all in queued and cached sections.
- `compare_runs.py OLD_LOG OLD_BUILD NEW_LOG NEW_BUILD` (Do 3); `section_table.py` and `SECTIONS.md` (Do 1).
