#!/bin/sh
# AC7: one command builds the MeTTaDinC M0 core and runs every M0 test.
#   tools/dcalc-run-all.sh        (CC/AR from PATH; gcc 11+ or zig cc)
# Exit 0 iff the build and all suites pass.  The last step builds a patched
# scratch CeTTa (tools/dcalc-cetta-smoke.sh) and runs the MeTTa smoke tests;
# CETTA_CFLAGS overrides the extra CeTTa CFLAGS; the default (-Wno-error=stringop-overflow
# -Wno-error=maybe-uninitialized) is what gcc 11.4 / Ubuntu 22.04 needs (review 3 F1).
set -u
# M3 proof backend: check_claims (F01/F03/F04/F06 Checked), m3_gates and m3_tv need the pinned
# CaDiCaL rel-3.0.1 and cake_lpr 033aad5 via DCALC_CADICAL / DCALC_CAKE_LPR (see
# docs/PROOF-BACKEND.md). Without them those rows are Conditional by design.
if [ -z "${DCALC_CADICAL:-}" ] || [ -z "${DCALC_CAKE_LPR:-}" ]; then
  echo "dcalc-run-all: DCALC_CADICAL and DCALC_CAKE_LPR must name the pinned proof tools (docs/PROOF-BACKEND.md)"; exit 2
fi
# review-fixes D2: dcalc refuses an unpinned backend (fail closed), so the sha256 pins are required too
# (tools/dcalc-proof-backend.sh prints them).
if [ -z "${DCALC_CADICAL_SHA256:-}" ] || [ -z "${DCALC_CAKE_LPR_SHA256:-}" ]; then
  echo "dcalc-run-all: DCALC_CADICAL_SHA256 and DCALC_CAKE_LPR_SHA256 must pin the proof tools (docs/PROOF-BACKEND.md)"; exit 2
fi
ROOT=$(cd "$(dirname "$0")/.." && pwd)
cd "$ROOT" || exit 2
CC=${CC:-gcc}
rc=0
step() { echo "== $*"; }
R="python3 tools/dcalc_res.py"; rm -f build/dcalc-resources.tsv
step build;            $R build "cd src/dcalc && make -s CC='$CC'" || exit 1
step test_boundaries;  $R test_boundaries "$CC -std=c11 -Wall -Wextra -O2 -Isrc/dcalc tests/dcalc/test_boundaries.c build/dcalc/libdcalc.a -lm -o build/dcalc/test_boundaries && { build/dcalc/test_boundaries > build/test_boundaries.out; r=\$?; tail -1 build/test_boundaries.out; exit \$r; }" || rc=1
step qrat;             $R qrat "$CC -std=c11 -Wall -Wextra -O2 -Isrc/dcalc tests/dcalc/qrat/qrat_driver.c src/dcalc/qrat.c -o build/dcalc/qrat_driver && python3 tests/dcalc/qrat/test_qrat.py build/dcalc/qrat_driver" || rc=1   # D1 bignum unit test (t-2026-11-24-mettadinc-d1-exact-rationals)
step check_claims;     $R check_claims "python3 tests/dcalc/check_claims.py > build/check_claims.out; r=\$?; tail -4 build/check_claims.out; exit \$r" || rc=1
step negative_suite;   $R negative_suite "python3 tests/dcalc/negative/run_negative.py" || rc=1
step refuted_abs;      $R refuted_abs "sh tests/dcalc/refuted_abs/run_refuted_abs.sh" || rc=1
step envelope;         $R envelope "python3 tests/dcalc/envelope/run_envelope.py > build/envelope.out; r=\$?; tail -3 build/envelope.out; exit \$r" || rc=1
step limits;           $R limits "python3 tests/dcalc/limits/run_limits.py" || rc=1
step limits_sanitized; $R limits_sanitized "cd src/dcalc && make -s CC='$CC' BUILD=../../build/dcalc-sanitized CFLAGS='-std=c11 -Wall -Wextra -g -O1 -fsanitize=address,undefined -fno-sanitize-recover=all' && cd ../.. && DCALC=build/dcalc-sanitized/dcalc python3 tests/dcalc/limits/run_limits.py" || rc=1
step mutation;         $R mutation "python3 tests/dcalc/mutate.py" || rc=1
step held;             $R held "python3 tests/dcalc/held/run_held.py" || rc=1
step registry_gen;     $R registry_gen "python3 tools/gen_registry.py --check" || rc=1
step package;          $R package "python3 tests/dcalc/package/run_package.py > build/package.out; r=\$?; tail -5 build/package.out; exit \$r" || rc=1
step admission_mutations; $R admission_mutations "python3 tests/dcalc/mutations/run_mutations.py > build/admission_mutations.out; r=\$?; tail -1 build/admission_mutations.out; exit \$r" || rc=1
step m2_claims;        $R m2_claims "python3 tests/dcalc/check_claims_m2.py > build/m2_claims.out; r=\$?; tail -1 build/m2_claims.out; exit \$r" || rc=1
step m2_gates;         $R m2_gates "python3 tests/dcalc/mutations/run_m2_gates.py > build/m2_gates.out; r=\$?; tail -1 build/m2_gates.out; exit \$r" || rc=1
step m2_differential;  $R m2_differential "$CC -std=c11 -Wall -Wextra -O2 -Isrc/dcalc tests/dcalc/differential_m2.c build/dcalc/libdcalc.a -lm -o build/dcalc/differential_m2 && build/dcalc/differential_m2 20261110 5000 7" || rc=1
step m2_screen;  $R m2_screen "$CC -std=c11 -Wall -Wextra -O2 -Isrc/dcalc tests/dcalc/screen_m2.c build/dcalc/libdcalc.a -lm -o build/dcalc/screen_m2 && build/dcalc/screen_m2 20261110" || rc=1
step m2_claimless;     $R m2_claimless "python3 tests/dcalc/claimless/run_claimless.py > build/m2_claimless.out; r=\$?; tail -1 build/m2_claimless.out; exit \$r" || rc=1
step m3_incremental;    $R m3_incremental "cd src/dcalc && make -s CC='$CC' tests && cd ../.. && build/dcalc/m3_incremental > build/m3_incremental.out; r=\$?; tail -1 build/m3_incremental.out; exit \$r" || rc=1
step m3_gates;         $R m3_gates "python3 tests/dcalc/mutations/run_m3_gates.py > build/m3_gates.out; r=\$?; tail -1 build/m3_gates.out; exit \$r" || rc=1
step m3_tv;            $R m3_tv "sh tests/dcalc/tv/run_tv.sh" || rc=1
step m4_gates;         $R m4_gates "python3 tests/dcalc/m4/run_m4_gates.py > build/m4_gates.out; r=\$?; tail -1 build/m4_gates.out; exit \$r" || rc=1
step m4_estimates;     $R m4_estimates "$CC -std=c11 -Wall -Wextra -O2 -Isrc/dcalc tests/dcalc/m4/test_estimates.c build/dcalc/libdcalc.a -lm -o build/dcalc/test_estimates && build/dcalc/test_estimates docs/e0/docs/06_wmtm_worked_example/validation_bundle > build/m4_estimates.out; r=\$?; tail -1 build/m4_estimates.out; exit \$r" || rc=1
step m4_coverage;      $R m4_coverage "$CC -std=c11 -Wall -Wextra -O2 -Isrc/dcalc tests/dcalc/m4/sim_coverage.c build/dcalc/libdcalc.a -lm -o build/dcalc/sim_coverage && build/dcalc/sim_coverage 20261112 2000 > build/m4_coverage.out; r=\$?; tail -1 build/m4_coverage.out; exit \$r" || rc=1
step m4_coverage_01;   $R m4_coverage_01 "build/dcalc/sim_coverage 20261112 2000 0.01 > build/m4_coverage_01.out; r=\$?; tail -1 build/m4_coverage_01.out; exit \$r" || rc=1
step cetta_smoke;      if [ "${DCALC_SKIP_CETTA:-0}" = 1 ]; then echo "skipped (DCALC_SKIP_CETTA=1)"; else $R cetta_smoke "tools/dcalc-cetta-smoke.sh" || rc=1; fi
# review 1 F3: record the CeTTa weak-barbed script verdicts whenever the scratch CeTTa exists
# (built by cetta_smoke).  Recorded only: (ScriptCostBudget d), Horizon None, Oracle False.
step m5_weakbarbed;    if [ -x build/cetta-dcalc/cetta ] && [ -f build/cetta-dcalc/scripts/rhocalc_bounded_bisimulation.py ]; then $R m5_weakbarbed "python3 tests/dcalc/m5/weakbarbed_record.py build/cetta-dcalc \"$ROOT/build/cetta-dcalc/cetta\" build/m5_weakbarbed.tsv" || rc=1; else echo "skipped (no CeTTa scratch build at build/cetta-dcalc; run cetta_smoke first)"; fi
# review 2 F5: m5_gates runs after m5_weakbarbed so the recorded-verdict row sees build/m5_weakbarbed.tsv on a fresh tree
step m5_gates;         $R m5_gates "python3 tests/dcalc/m5/run_m5_gates.py > build/m5_gates.out; r=\$?; tail -1 build/m5_gates.out; exit \$r" || rc=1   # M5 (t-2026-11-12-mettadinc-m5)
step m6_gates;         $R m6_gates "python3 tests/dcalc/m6/run_m6_gates.py > build/m6_gates.out; r=\$?; tail -1 build/m6_gates.out; exit \$r" || rc=1   # M6 (t-2026-11-13-mettadinc-m6, review-1 F5)
step m6rest_gates;     $R m6rest_gates "python3 tests/dcalc/m6rest/run_m6rest_gates.py > build/m6rest_gates.out; r=\$?; tail -1 build/m6rest_gates.out; exit \$r" || rc=1   # M6-rest gates (LP LCR, merge model, CompleteHive incl. Output Hive, associators, arrow kinds; review 1 F5)
step m6graded_gates;   $R m6graded_gates "python3 tests/dcalc/m6graded/run_m6graded_gates.py > build/m6graded_gates.out; r=\$?; tail -1 build/m6graded_gates.out; exit \$r" || rc=1   # m6-graded (t-2026-11-13-mettadinc-m6-graded)
step m7_gates;         $R m7_gates "python3 tests/dcalc/mutations/run_m7_gates.py > build/m7_gates.out; r=\$?; tail -1 build/m7_gates.out; exit \$r" || rc=1   # M7 negative gates (t-2026-11-14-mettadinc-m7)
step m7_replay;        $R m7_replay "sh tests/dcalc/m7/run_m7_replay.sh > build/m7_replay.out; r=\$?; tail -1 build/m7_replay.out; exit \$r" || rc=1   # M7 independent replay of W/N/Q/X/Z fixtures
step review_fixes;     $R review_fixes "python3 tests/dcalc/review_fixes/run_review_fixes.py > build/review_fixes.out; r=\$?; tail -1 build/review_fixes.out; exit \$r" || rc=1   # D1, partial Cases, D2 fail-closed, Cone reason (t-2026-11-14-mettadinc-review-fixes)
step m0_subset_reach;  $R m0_subset_reach "python3 tests/dcalc/m0_subset_reach/run_m0_subset_reach.py > build/m0_subset_reach.out; r=\$?; tail -1 build/m0_subset_reach.out; exit \$r" || rc=1   # Subset/Reach carriers in Crisp M0 (t-2026-11-20-mettadinc-m0-subset-reach)
step m0_mapcall;      $R m0_mapcall "python3 tests/dcalc/m0_mapcall/run_m0_mapcall.py > build/m0_mapcall.out; r=\$?; tail -1 build/m0_mapcall.out; exit \$r" || rc=1   # WX-MAPCALL (t-2026-12-01-mettadinc-wx-mapcall): map calls in bodies, plain/param/partial/port family
step wx_graded;       $R wx_graded "python3 tests/dcalc/wx_graded/run_wx_graded.py > build/wx_graded.out; r=\$?; tail -1 build/wx_graded.out; exit \$r" || rc=1   # WX-GRADED (t-2026-12-01-mettadinc-wx-graded): crisp If/Eq/And/Or/Not conditions, Div, NatArith heads in Graded maps
step wx_graded_mutants; $R wx_graded_mutants "python3 tests/dcalc/wx_graded/run_wx_graded_mutants.py > build/wx_graded_mutants.out; r=\$?; tail -1 build/wx_graded_mutants.out; exit \$r" || rc=1   # WX-GRADED review 1 F3: control + one source mutant per Graded form (Eq unnormalised, Div to float, If/Eq/And/Or/Not/Le/Lt/Min/Max/Quot/Rem/Sub, Body Div gate, Sub Graded gate) must fail run_wx_graded.py
step wx_transfer_mutants; $R wx_transfer_mutants "python3 tests/dcalc/wx_transfer/run_wx_transfer_mutants.py > build/wx_transfer_mutants.out; r=\$?; tail -1 build/wx_transfer_mutants.out; exit \$r" || rc=1   # WX-TRANSFER review 1 F3: control + one source mutant per WX-TRANSFER site (Within <=, tolerance, decl reuse, shallow reuse, inliner/Value field dropped) must fail run_m6_gates
step wx_bvtable_gates; $R wx_bvtable_gates "python3 tests/dcalc/wx_bvtable/run_bvt_gates.py > build/wx_bvtable_gates.out; r=\$?; tail -1 build/wx_bvtable_gates.out; exit \$r" || rc=1   # T-BVTABLE (t-2026-12-16-mettadinc-wx-bvtable): BitVector carriers and ops on the table engine vs Ben's metta_eval.py, negatives, release
step wx_bvtable_mutants; $R wx_bvtable_mutants "python3 tests/dcalc/wx_bvtable/run_bvt_mutants.py > build/wx_bvtable_mutants.out; r=\$?; tail -1 build/wx_bvtable_mutants.out; exit \$r" || rc=1   # T-BVTABLE: 1 control + 9 mutants (bit order, width, PopCount, BitOr, bound, SetBit index, Meet, Slice end, IsZero)
step wx_small_gates; $R wx_small_gates "python3 tests/dcalc/wx_small/run_small_gates.py > build/wx_small_gates.out; r=\$?; tail -1 build/wx_small_gates.out; exit \$r" || rc=1   # T-SMALL (t-2026-12-16-mettadinc-wx-small): bare-Representation InduceApprox, InduceExact (Output D Representation) without Hyperseed, BitVectors width reasons; both modes
step wx_small_mutants; $R wx_small_mutants "python3 tests/dcalc/wx_small/run_small_mutants.py > build/wx_small_mutants.out; r=\$?; tail -1 build/wx_small_mutants.out; exit \$r" || rc=1   # T-SMALL: 1 control + 7 mutants (bare non-Rep accepted, wrong carrier, Output on induced source, bare in release, Output needs Hyperseed, 2 BitVectors reasons dropped)
step wx_sym_gates; $R wx_sym_gates "python3 tests/dcalc/wx_sym/run_sym_gates.py > build/wx_sym_gates.out; r=\$?; tail -1 build/wx_sym_gates.out; exit \$r" || rc=1   # T-SYM (t-2026-12-16-mettadinc-wx-sym): wide CheckNow, InduceExact/Defects on projections, behavioral refutation, cone and discrete quotients, reach scopes; every Proof re-checked by cake_lpr
step wx_sym_mutants; $R wx_sym_mutants "python3 tests/dcalc/wx_sym/run_sym_mutants.py > build/wx_sym_mutants.out; r=\$?; tail -1 build/wx_sym_mutants.out; exit \$r" || rc=1   # T-SYM: 1 control + 10 mutants (silent limit widenings, skipped reach obligations, Checked without a replayed proof)
step wx_sym_replay_neg; $R wx_sym_replay_neg "python3 tests/dcalc/wx_sym/run_replay_neg.py > build/wx_sym_replay_neg.out; r=\$?; tail -1 build/wx_sym_replay_neg.out; exit \$r" || rc=1   # T-SYM: the independent replay (replay_sym_wx.py) rejects 14 corrupted ex2 answers; control replays clean
step wx_dproc_gates; $R wx_dproc_gates "python3 tests/dcalc/wx_dproc/run_dproc_gates.py > build/wx_dproc_gates.out; r=\$?; tail -1 build/wx_dproc_gates.out; exit \$r" || rc=1   # T-DPROC + T-LAWMAP (t-2026-12-17-mettadinc-wx-dproc-lawmap): ex4 rows 1-21 = doc03 Table 19, replayed by replay_dproc.py; near-tie CheckOptimal, last-action pullback, Switch/Cases in Coin/Image/Indep = metta_eval; 9 corrupted answers rejected
step wx_dproc_mutants; $R wx_dproc_mutants "python3 tests/dcalc/wx_dproc/run_dproc_mutants.py > build/wx_dproc_mutants.out; r=\$?; tail -1 build/wx_dproc_mutants.out; exit \$r" || rc=1   # T-DPROC + T-LAWMAP: 1 control + 8 mutants (estimated/skipped CheckOptimal, pullback drops an action, wrong map-call binding, Switch mis-dispatch)
step wx_ratarith_gates; $R wx_ratarith_gates "python3 tests/dcalc/wx_ratarith/run_ratarith.py > build/wx_ratarith_gates.out; r=\$?; tail -1 build/wx_ratarith_gates.out; exit \$r" || rc=1   # T-RATARITH (t-2026-12-17-mettadinc-wx-ratarith): exact RationalArith values both modes, registry/M4_LIBS agreement, ls 21-24 never Checked
step wx_ratarith_mutants; $R wx_ratarith_mutants "python3 tests/dcalc/wx_ratarith/run_ratarith_mutants.py > build/wx_ratarith_mutants.out; r=\$?; tail -1 build/wx_ratarith_mutants.out; exit \$r" || rc=1   # T-RATARITH: control + 11 mutants (float fallback Le/Lt/Min/Max, non-normalised, zero denominator answered, registry/M4_LIBS/first_release disagree)
step wx_table_symreq_gates; $R wx_table_symreq_gates "python3 tests/dcalc/wx_table_symreq/run_table_symreq.py > build/wx_table_symreq_gates.out; r=\$?; tail -1 build/wx_table_symreq_gates.out; exit \$r" || rc=1   # T-TABLE-SYMREQ (t-2026-12-18-mettadinc-wx-table-symreq): CheckBlockPartition on the table engine beyond release: hand-answered fixtures, mg 10 11 78-82 both modes, no symbolic call, table vs symbolic cross-check
step wx_table_symreq_mutants; $R wx_table_symreq_mutants "python3 tests/dcalc/wx_table_symreq/run_table_symreq_mutants.py > build/wx_table_symreq_mutants.out; r=\$?; tail -1 build/wx_table_symreq_mutants.out; exit \$r" || rc=1   # T-TABLE-SYMREQ: control + mutants (ignores a block, gap/overlap answered Checked, no Constancy/Stability/Membership, Any overrides, reach truncated, fires in release, calls symbolic)
step e2e_fresh;        $R e2e_fresh "python3 tests/dcalc/examples_e2e/check_e2e_fresh.py > build/e2e_fresh.out; r=\$?; tail -1 build/e2e_fresh.out; exit \$r" || rc=1   # WX-GRADED v2 review 1 F1: committed examples_e2e out/*.tsv and doc0N_*.md must match a fresh run of the current binary (pinned backend)
step m0_bool_observe;  $R m0_bool_observe "python3 tests/dcalc/m0_bool_observe/run_m0_bool_observe.py > build/m0_bool_observe.out; r=\$?; tail -1 build/m0_bool_observe.out; exit \$r" || rc=1   # (To Bool) Observe ports in Crisp M0 (t-2026-11-23-mettadinc-m0-bool-observe)
step m0_typeform_maps; $R m0_typeform_maps "python3 tests/dcalc/m0_typeform_maps/run_m0_typeform_maps.py > build/m0_typeform_maps.out; r=\$?; tail -1 build/m0_typeform_maps.out; exit \$r" || rc=1   # type-form From/To maps in Crisp M0 (t-2026-11-23-mettadinc-m0-typeform-maps)
step m0_like;          $R m0_like "python3 tests/dcalc/m0_like/run_m0_like.py > build/m0_like.out; r=\$?; tail -1 build/m0_like.out; exit \$r" || rc=1   # Machine Like in Crisp M0 (t-2026-11-23-mettadinc-m0-like-machines)
step m0_body_maps;     $R m0_body_maps "python3 tests/dcalc/m0_body_maps/run_m0_body_maps.py > build/m0_body_maps.out; r=\$?; tail -1 build/m0_body_maps.out; exit \$r" || rc=1   # (Body ($v) e) maps in Crisp M0 (t-2026-11-24-mettadinc-m0-body-maps)
step m0_cases_logic;  $R m0_cases_logic "python3 tests/dcalc/m0_cases_logic/run_m0_cases_logic.py > build/m0_cases_logic.out; r=\$?; tail -1 build/m0_cases_logic.out; exit \$r" || rc=1   # If/Eq/And/Or/Not in Crisp M0 Cases bodies (t-2026-11-23-mettadinc-m0-cases-logic)
step m0_gap_g;        $R m0_gap_g "python3 tests/dcalc/m0_gap_g/run_m0_gap_g.py > build/m0_gap_g.out; r=\$?; tail -1 build/m0_gap_g.out; exit \$r" || rc=1   # (To Bool) Observe maps with a type-form From in Crisp M0 (t-2026-11-24-mettadinc-m0-gap-g)
step families;         $R families "python3 tests/dcalc/families/run_families.py > build/families.out; r=\$?; tail -1 build/families.out; exit \$r" || rc=1   # Families elaborator: Crisp folds, Initiation (t-2026-11-24-mettadinc-families review 1)
step stoch_reach;      $R stoch_reach "python3 tests/dcalc/stoch_reach/run_stoch_reach.py > build/stoch_reach.out; r=\$?; tail -1 build/stoch_reach.out; exit \$r" || rc=1   # stochastic Reach reader (t-2026-11-24-mettadinc-stoch-reach-reader, review-1 F3)
step families_mutants; $R families_mutants "python3 tests/dcalc/families/run_families_mutants.py > build/families_mutants.out; r=\$?; tail -1 build/families_mutants.out; exit \$r" || rc=1   # source mutants (Eq-false, And-as-Or, For drops last element, ForAll/Exists drops last element) must fail run_families, without ex2 (t-2026-11-26-mettadinc-families-followups-v2, t-2026-11-26-mettadinc-families-gates-2)
step differential;     if [ "${DCALC_SKIP_DIFFERENTIAL:-0}" = 1 ]; then echo "skipped (DCALC_SKIP_DIFFERENTIAL=1)"; else $R differential "sh tests/dcalc/differential/gate.sh build/dcalc/dcalc > build/differential_gate.out; r=\$?; tail -1 build/differential_gate.out; exit \$r" || rc=1; fi   # optional differential gate (t-2026-11-18-mettadinc-m4m6-differential)
step natarith;         $R natarith "python3 tests/dcalc/natarith/run_natarith.py > build/natarith.out; r=\$?; tail -1 build/natarith.out; exit \$r" || rc=1   # NatArith exact values per primitive (both modes) + explicit-vs-symbolic agreement (t-2026-11-26-mettadinc-natarith-v2)
step natarith_mutants; $R natarith_mutants "python3 tests/dcalc/natarith/run_natarith_mutants.py > build/natarith_mutants.out; r=\$?; tail -1 build/natarith_mutants.out; exit \$r" || rc=1   # one source mutant per NatArith primitive (model.c + ops_sym.c) must fail run_natarith
step laws;             $R laws "python3 tests/dcalc/laws/run_laws.py > build/laws.out; r=\$?; tail -1 build/laws.out; exit \$r" || rc=1   # Laws exact law/mean values (Point/Coin/Indep/Image/LawOf/Expect, computed bodies) vs hand rationals + docs/e0 metta_eval.py reference (t-2026-11-27-mettadinc-laws)
step laws_mutants;     $R laws_mutants "python3 tests/dcalc/laws/run_laws_mutants.py > build/laws_mutants.out; r=\$?; tail -1 build/laws_mutants.out; exit \$r" || rc=1   # one source mutant per Laws primitive (laws.c) must fail run_laws
step maprules;         $R maprules "python3 tests/dcalc/maprules/run_maprules.py > build/maprules.out; r=\$?; tail -1 build/maprules.out; exit \$r" || rc=1   # shared map rules (maprules.h): one map per rule per loader/profile gives InvalidInput, controls decided, both modes (t-2026-11-26-mettadinc-shared-loader)
step maprules_mutants; $R maprules_mutants "python3 tests/dcalc/maprules/run_maprules_mutants.py > build/maprules_mutants.out; r=\$?; tail -1 build/maprules_mutants.out; exit \$r" || rc=1   # one build per rule x loader with the shared call removed must fail run_maprules on that rule's row (t-2026-11-26-mettadinc-shared-loader)
step engine_limits;    $R engine_limits "python3 tests/dcalc/engine_limits/run_engine_limits.py > build/engine_limits.out; r=\$?; tail -1 build/engine_limits.out; exit \$r" || rc=1   # engine limits answer Unsupported (>8 symbolic machines, NatArith failure value), real module errors stay InvalidInput (t-2026-11-27-mettadinc-engine-limits-unsupported)
step monitors;         $R monitors "python3 tests/dcalc/monitors/run_monitors.py > build/monitors.out; r=\$?; tail -1 build/monitors.out; exit \$r" || rc=1   # Monitors exact CheckMonitor/Detect answers (fixtures + doc04/05/06 claims on pinned streams) (t-2026-11-27-mettadinc-monitors)
step monitors_mutants; $R monitors_mutants "python3 tests/dcalc/monitors/run_monitors_mutants.py > build/monitors_mutants.out; r=\$?; tail -1 build/monitors_mutants.out; exit \$r" || rc=1   # one source mutant per Monitors form and wiring site (ops_mon.c, api.c, families.c, ops_dispatch.c, admit.c) must fail run_monitors
step resources;        cat build/dcalc-resources.tsv
echo "dcalc-run-all: $([ $rc = 0 ] && echo PASS || echo FAIL)"
exit $rc
