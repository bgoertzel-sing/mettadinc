# dcalc-run-all: where the time goes (runall-speed Do 1)

Source logs (the `resource STEP: ...` lines `tools/dcalc_res.py` prints; regenerate with
`python3 tests/dcalc/runall_speed/section_table.py s21=LOG s20=LOG s19=LOG`):

| run | log | sections | wall sum | CPU sum (user+sys) |
|---|---|---|---|---|
| s21 | step 21 run at ef91adb (wx-ls-motivation lane ra5, 12-24, loaded host) | 95 | 27084 s (7.5 h) | 15318 s |
| s20 | step 20 run (m2-large lane, 12-23) | 92 | 24941 s (6.9 h) | 15416 s |
| s19 | step 19 run (ex1-weakest lane, 12-23, quiet host) | 90 | 13682 s (3.8 h) | 13565 s |

CPU is stable (13.6k to 15.4k s); wall doubles when another run-all shares the 3.5-CPU cgroup
(s19 vs s21). So the run is CPU-bound, and the way to halve wall time under load is to do less
repeated work, not only to run more at once. Peak child RSS is 0.6 GiB, so memory is not the limit.

## Causes of the ten longest sections (s21 order)

1. **wx_transfer_mutants** (3177 s CPU, 16 rows): each mutant copies `src/dcalc`, builds dcalc from
   scratch (about 17 s CPU) and runs the whole of `run_m6_gates.py` (about 180 s CPU), although
   every mutant names the one or two m6 gates that must catch it.
2. **e2e_fresh** (1724 s): runs all seven examples in both modes; ex1 `--beyond-release`
   alone takes about 1350 s CPU (1312 s user at c781b5c, 1396 s at ef91adb, lsm lane cpucmp) and is run again, unchanged, by sections 3 and 5.
3. **wx_plainimport_gates** (1602 s): ex1 `--beyond-release` (same binary, same bundle, same
   arguments as in e2e_fresh) plus canary and forty_bits in both modes.
4. **monitors_mutants** (1069 s, 19 rows): full copy and full rebuild per mutant (17 s) plus
   `run_monitors` (about 39 s).
5. **wx_until_gates** (868 s in s21, exit 1 = timeout under load; 1500 s in s19/s20): ex1 docs
   rows in both modes: the same two ex1 runs as e2e_fresh, plus the Until oracle.
6. **wx_table_symreq_mutants** (603 s, 11 rows), 7. **wx_checkinterp_mutants** (495 s, 9 rows),
   8. **wx_graded_mutants** (359 s, 20 rows): full rebuild per mutant plus the section's gate script.
9. **m6_gates** (s21 wall 994 s but CPU 67 s, exit 1): starved under load until its 120 s per-call
   timeouts fired; on a quiet host 200 s CPU. Not a cost problem but a load-sensitivity one.
10. **maprules_mutants** (698 s, 38 rows): the gate is cheap, so about 95% is 38 full rebuilds.

Overall: the 23 mutant sections are 9717 s of the 15318 s CPU (63%), 287 mutant rows; each row
pays a from-scratch build (17 s floor, about 4900 s in total) although a mutant changes one
source file. ex1 `--beyond-release` runs three times per run-all on the same binary, bundle and arguments
(e2e_fresh, wx_plainimport_gates, wx_until_gates): about 2700 s CPU of repeats. (ex1 release runs
twice but answers Unsupported throughout, so it is cheap.)

## Per-section table (wall and CPU seconds, exit code, longest s21 first)

| # | section | s21 wall s | s21 CPU s | s21 exit | s20 wall s | s20 CPU s | s20 exit | s19 wall s | s19 CPU s | s19 exit | max RSS MiB |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | wx_transfer_mutants | 3362 | 3177 | 0 | 3808 | 3131 | 0 | 1739 | 3159 | 0 | 147 |
| 2 | e2e_fresh | 2328 | 1724 | 0 | 1753 | 1626 | 0 | 1778 | 1582 | 0 | 631 |
| 3 | wx_plainimport_gates | 2312 | 1602 | 0 | 1795 | 1502 | 0 | 1593 | 1494 | 0 | 97 |
| 4 | monitors_mutants | 2175 | 1069 | 0 | 1205 | 1047 | 0 | 505 | 434 | 0 | 373 |
| 5 | wx_until_gates | 1802 | 868 | 1 | 1594 | 1505 | 0 | 1647 | 1495 | 0 | 97 |
| 6 | wx_table_symreq_mutants | 1471 | 603 | 0 | 637 | 579 | 0 | 367 | 241 | 0 | 373 |
| 7 | wx_checkinterp_mutants | 1250 | 495 | 0 | 513 | 473 | 0 | 295 | 198 | 0 | 373 |
| 8 | wx_graded_mutants | 1114 | 359 | 0 | 977 | 341 | 0 | 400 | 326 | 0 | 146 |
| 9 | m6_gates | 994 | 67 | 1 | 333 | 204 | 0 | 237 | 207 | 0 | 19 |
| 10 | maprules_mutants | 957 | 698 | 0 | 346 | 642 | 0 | 369 | 627 | 0 | 147 |
| 11 | m6graded_gates | 752 | 72 | 0 | 120 | 62 | 0 | 75 | 60 | 0 | 58 |
| 12 | natarith_mutants | 712 | 348 | 0 | 377 | 329 | 0 | 392 | 326 | 0 | 146 |
| 13 | wx_stats_mutants | 655 | 259 | 0 | 239 | 213 | 0 | 314 | 213 | 0 | 146 |
| 14 | wx_table_symreq_gates | 547 | 402 | 0 | 2131 | 356 | 0 | 169 | 125 | 0 | 631 |
| 15 | wx_mg_lowering_mutants | 533 | 386 | 0 | 401 | 369 | 0 | 164 | 153 | 0 | 373 |
| 16 | wx_m2large_mutants | 477 | 326 | 0 | 354 | 315 | 0 | - | - | - | 325 |
| 17 | wx_dproc_mutants | 466 | 225 | 0 | 396 | 219 | 0 | 257 | 216 | 0 | 147 |
| 18 | wx_sym_mutants | 408 | 264 | 0 | 657 | 253 | 0 | 324 | 246 | 0 | 147 |
| 19 | laws_mutants | 370 | 190 | 0 | 206 | 182 | 0 | 215 | 179 | 0 | 147 |
| 20 | wx_weakest_gates | 357 | 264 | 0 | 273 | 260 | 0 | 302 | 260 | 0 | 74 |
| 21 | m3_tv | 338 | 34 | 0 | 54 | 30 | 0 | 56 | 30 | 0 | 77 |
| 22 | wx_fornonsym_mutants | 293 | 216 | 0 | 232 | 198 | 0 | 219 | 195 | 0 | 146 |
| 23 | wx_bvtable_mutants | 290 | 194 | 0 | 2464 | 214 | 0 | 215 | 182 | 0 | 147 |
| 24 | wx_ratarith_mutants | 290 | 184 | 0 | 2250 | 196 | 0 | 234 | 168 | 0 | 147 |
| 25 | wx_until_mutants | 259 | 122 | 0 | 140 | 115 | 0 | 120 | 113 | 0 | 146 |
| 26 | wx_ex3graded_mutants | 225 | 162 | 0 | 166 | 150 | 0 | 160 | 148 | 0 | 147 |
| 27 | wx_importscope_mutants | 212 | 24 | 0 | 40 | 14 | 0 | 19 | 12 | 0 | 51 |
| 28 | families | 187 | 103 | 0 | 87 | 80 | 0 | 104 | 78 | 0 | 631 |
| 29 | wx_sym_replay_neg | 184 | 89 | 0 | 101 | 63 | 0 | 87 | 71 | 0 | 634 |
| 30 | wx_small_mutants | 179 | 135 | 0 | 482 | 137 | 0 | 160 | 128 | 0 | 147 |
| 31 | wx_weakest_mutants | 177 | 123 | 0 | 136 | 115 | 0 | 132 | 112 | 0 | 146 |
| 32 | negative_suite | 138 | 40 | 0 | 66 | 32 | 0 | 41 | 31 | 0 | 149 |
| 33 | wx_lsmotiv_mutants | 130 | 88 | 0 | - | - | - | - | - | - | 61 |
| 34 | m3_gates | 125 | 13 | 1 | 73 | 42 | 0 | 49 | 42 | 0 | 149 |
| 35 | families_mutants | 124 | 70 | 0 | 74 | 65 | 0 | 77 | 65 | 0 | 146 |
| 36 | differential | 121 | 56 | 0 | 60 | 55 | 0 | 64 | 55 | 0 | 49 |
| 37 | monitors | 89 | 39 | 0 | 41 | 39 | 0 | 8 | 7 | 0 | 373 |
| 38 | m5_gates | 83 | 6 | 0 | 8 | 5 | 0 | 5 | 5 | 0 | 42 |
| 39 | wx_checkinterp_gates | 82 | 37 | 0 | 38 | 36 | 0 | 6 | 6 | 0 | 372 |
| 40 | m0_gap_g | 62 | 37 | 0 | 40 | 37 | 0 | 8 | 6 | 0 | 373 |
| 41 | wx_m2large_mg | 51 | 38 | 0 | 41 | 38 | 0 | - | - | - | 372 |
| 42 | wx_mg_lowering_gates | 45 | 38 | 0 | 41 | 37 | 0 | 6 | 6 | 0 | 373 |
| 43 | m4_coverage_01 | 43 | 3 | 0 | 4 | 3 | 0 | 4 | 3 | 0 | 9 |
| 44 | m4_coverage | 41 | 3 | 0 | 4 | 3 | 0 | 3 | 3 | 0 | 31 |
| 45 | wx_m2large_gates | 40 | 30 | 0 | 31 | 30 | 0 | - | - | - | 324 |
| 46 | review_fixes | 22 | 1 | 0 | 4 | 1 | 0 | 3 | 1 | 0 | 58 |
| 47 | m5_weakbarbed | 22 | 1 | 0 | - | - | - | 2 | 1 | 0 | 11 |
| 48 | mutation | 21 | 3 | 0 | 6 | 3 | 0 | 3 | 3 | 0 | 17 |
| 49 | wx_dproc_gates | 18 | 8 | 0 | 11 | 8 | 0 | 10 | 8 | 0 | 18 |
| 50 | m7_replay | 17 | 1 | 0 | 2 | 0 | 0 | 2 | 1 | 0 | 58 |
| 51 | check_claims | 13 | 1 | 0 | 2 | 1 | 0 | 1 | 1 | 0 | 55 |
| 52 | m7_gates | 12 | 1 | 0 | 2 | 1 | 0 | 1 | 0 | 0 | 55 |
| 53 | m2_differential | 10 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 30 |
| 54 | admission_mutations | 8 | 1 | 0 | 2 | 1 | 0 | 1 | 1 | 0 | 13 |
| 55 | m6rest_gates | 7 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 |
| 56 | wx_stats_gates | 7 | 4 | 0 | 4 | 3 | 0 | 3 | 3 | 0 | 11 |
| 57 | cetta_smoke | 6 | 0 | 0 | 0 | 0 | 2 | 662 | 484 | 0 | 432 |
| 58 | package | 6 | 1 | 0 | 2 | 1 | 0 | 1 | 1 | 0 | 58 |
| 59 | wx_fornonsym_gates | 5 | 4 | 0 | 4 | 3 | 0 | 4 | 3 | 0 | 18 |
| 60 | m2_gates | 5 | 1 | 0 | 4 | 1 | 0 | 2 | 1 | 0 | 17 |
| 61 | wx_graded | 5 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 10 |
| 62 | wx_sym_gates | 5 | 1 | 0 | 9 | 1 | 0 | 2 | 1 | 0 | 15 |
| 63 | m0_typeform_maps | 4 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 15 |
| 64 | limits_sanitized | 4 | 0 | 0 | 68 | 37 | 0 | 47 | 36 | 0 | 360 |
| 65 | wx_lsmotiv_gates | 4 | 2 | 0 | - | - | - | - | - | - | 48 |
| 66 | m4_gates | 3 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 18 |
| 67 | m4_estimates | 3 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 35 |
| 68 | test_boundaries | 2 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 32 |
| 69 | qrat | 2 | 0 | 0 | 1 | 0 | 0 | 1 | 0 | 0 | 35 |
| 70 | refuted_abs | 2 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 16 |
| 71 | wx_ratarith_gates | 2 | 1 | 0 | 1 | 1 | 0 | 1 | 1 | 0 | 11 |
| 72 | m0_mapcall | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 9 |
| 73 | wx_importscope_gates | 2 | 1 | 0 | 1 | 1 | 0 | 1 | 1 | 0 | 10 |
| 74 | envelope | 2 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 14 |
| 75 | m2_claims | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 17 |
| 76 | m0_body_maps | 2 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 17 |
| 77 | m0_bool_observe | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 |
| 78 | m0_like | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 16 |
| 79 | wx_bvtable_gates | 1 | 0 | 0 | 10 | 0 | 0 | 1 | 0 | 0 | 12 |
| 80 | stoch_reach | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 9 |
| 81 | m0_subset_reach | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 9 |
| 82 | m0_cases_logic | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 14 |
| 83 | wx_ex3graded_gates | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 11 |
| 84 | registry_gen | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 14 |
| 85 | natarith | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 12 |
| 86 | m2_screen | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 31 |
| 87 | wx_small_gates | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 9 |
| 88 | limits | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 14 |
| 89 | maprules | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 9 |
| 90 | engine_limits | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 9 |
| 91 | build | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 9 |
| 92 | held | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 9 |
| 93 | m2_claimless | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 9 |
| 94 | laws | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 11 |
| 95 | m3_incremental | 0 | 0 | 0 | 13 | 6 | 0 | 7 | 6 | 0 | 98 |

s21: 95 sections, wall sum 27084 s (7.52 h), CPU sum 15318 s, peak child RSS 631 MiB

s20: 92 sections, wall sum 24941 s (6.93 h), CPU sum 15416 s, peak child RSS 634 MiB

s19: 90 sections, wall sum 13682 s (3.80 h), CPU sum 13565 s, peak child RSS 631 MiB
