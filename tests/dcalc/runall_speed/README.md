# dcalc-run-all speed-up (t-2026-12-24-mettadinc-runall-speed)

Test tooling only: no file under `src/dcalc` changes, no section, row or time limit is removed.

- `tools/dcalc-run-all.sh`: same section list.  Default = the new way.  **Old way: `DCALC_RUNALL_OLD=1`** (every section in list
  order, one at a time, no cache).
- `tools/dcalc_sched.py`: two lanes.  Mutant sections and a few heavy gate sections are queued; the second lane starts on them
  after the build, the main lane runs the rest in list order and then helps empty the queue.  Of the sections queued so far, the
  one with the longest recorded wall time (`peaks.tsv`, third column; 600 s if not listed) starts first, so that no long
  section is left running alone at the end; this affects only the order, never a result.  Output of queued sections is
  printed at the end.  A queued section with a non-zero exit, or with no result, fails the run.  Memory rule: a section starts only if, after subtracting its known peak (`peaks.tsv`, max RSS of the step 21 run, or of a later new-way run for the sections added since; 700 MB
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
- `test_oldway.sh` (A7): with `DCALC_RUNALL_OLD=1` the script issues the same calls, in the same order, as the script on main before the rebase merge (ebcdaee; was ece0188 before the rebase).
- `run_a3.py` (A3): a broken engine and a surviving mutant fail the new run-all in queued and cached sections.
- `compare_runs.py OLD_LOG OLD_BUILD NEW_LOG NEW_BUILD` (Do 3); `section_table.py` and `SECTIONS.md` (Do 1).
- Rebase onto main (t-2026-12-25): `compare_runs.py` also compares the caught mutant names ('PASS  <name> caught by the gates') of wx_sym, wx_dproc, wx_bvtable and wx_small; `canary_names.sh` checks that removing or renaming one name gives DIFFERENT (the build outputs of both runs are in `logs/*_build`, see `logs/BUILD_DIRS.txt`). `step_lists.sh`: main, old way and new way list the same test steps. The new way writes `run-all start|end <time> commit <sha>` and the sha256 of build/dcalc/dcalc after the build and at the end of its log.

## Measured (logs/)

Same source for both runs: 65ec306b (steps 21 and 22 joined); the new way is that commit plus this branch (merge 6f204e9).

| | old way | new way |
|---|---|---|
| wall time | 17994 s | 9174 s (51 %) |
| CPU time, all sections | 19438 s | 11390 s |
| sum of section wall times | 18569 s | 17545 s |
| peak RSS of the whole run (sampled every 10 s) | not measured | 763 MiB |

- `compare.txt`: 101 sections, same exits, PASS and FAIL counts and caught mutants.
- `old_65ec306b_runall.log`: in the first run cetta_smoke failed (no CeTTa checkout, exit 2, 1.0 s), so that run ended FAIL.  cetta_smoke,
  m5_weakbarbed and m5_gates were rerun on the same commit and passed; their rerun lines replace the first ones here and the final word
  is changed to PASS.  The 17994 s do not include the 580 s of the cetta_smoke rerun; the 18569 s do.
- `new_6f204e9_mem.tsv`: memory and load samples of the new run (mean load 5.5 on 4 CPUs).
- What kept it above half: sections waited for CPU (17545 s of section wall for 11390 s of CPU); the second lane had no work for about
  12 minutes while cetta_smoke ran in the main lane; wx_plainimport_gates spent 910 s (0.8 s CPU) waiting for the result that
  wx_until_gates was computing in the other lane.
