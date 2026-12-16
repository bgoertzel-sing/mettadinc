# WX-SMALL (t-2026-12-16-mettadinc-wx-small): bare-Representation InduceApprox, Output form without Hyperseed, step-5 follow-ups

## Summary

The order asked for three small engine extensions and two follow-ups from step 5: InduceApprox naming a Representation directly (ex1 rows 39-41), InduceExact `(Output D Representation)` outside `(Use Hyperseed)` modules (ex1 row 7), the make_tables.py rule for the BitVectors `(Pairs P)` refusal (memory_goals rows 83-89), and BitVectors reasons in Cases-row and Eq width-mismatch refusals. All are in, beyond release only and marked as ours (T-SMALL); release outputs are unchanged.

No ex1 row in scope is newly answered. Row 7 (Staged2Machine) now gets past the Hyperseed gate and is refused InvalidInput, because its premise `Derive Staged2` (row 6) is already InvalidInput at the start commit: Staged2 is `(Refine StatusOnly (Preserve Encoding) (Until (Steps 2)))`, and dcalc does not read the bundle's PROPOSED `(Until (Steps n))` form (it knows `(Until Stable)`), while the document answers row 6 Checked. Row 7 is therefore listed as DIFFERS FROM DOCUMENT (document: Refuted); the next cause is that pre-existing refusal of the bounded `Until` form in row 6, outside this order. Rows 39-41 are still Unsupported, now with the right reason: the bare-Representation form is evaluated, but in GentleMemory the Representations RoundedTV20 and Grid10x7 sit on Machine Report, which is outside the M2 fragment beyond release (the same cause as GentleMemory rows 23-38). Admitting GentleMemory's Report machine is the next step for these rows and was not in this order. No other e2e row changed status; the complete byte-diff of 694 outputs changes only the two new fixture outputs and ex1 beyond rows 7 and 39-41 (belief_memory rerun with no timeout after review 1). Run-all: see the Do 6 section. The work is committed locally on hive/t-2026-12-16-mettadinc-wx-small and not pushed.

Start commit b3098f5 (main after PR 78, the merged wx-bvtable; the hive-recorded base 156f457 is its ancestor).

## What changed

- **Do 2, bare-Representation InduceApprox (ops_approx.c, 14904e3 + aff9428).** `(InduceApprox R ...)` with R a declared, admitted Representation induces on R's classes: the states of R's machine with equal codes under R's Encode map. Beyond release only; release mode keeps the M2 lowering refusal byte for byte (the same split as Do 3). A name that is not a Representation is refused InvalidInput naming its kind, by the request type check before the engine runs (gate texts: "M is a Machine, expected Representation", "Rf is a derivation of type Refinement, expected Representation", "enc is a Map, expected Representation", "undeclared name NoSuch (expected Representation)"); ops_approx.c repeats these checks with its own wording as a fallback. A Representation that is declared but not admitted, imported but not admitted, or not exact (toleranced codes) is Unsupported with that reason.
- **Do 3, InduceExact `(Output D Representation)` on every module (ops_induce.c, 0f2cd6c).** Beyond release the Output form is evaluated without `(Use Hyperseed)`; release keeps the lowering refusal. The existing M7 rules apply unchanged: a premise Derive that is not Checked makes the request InvalidInput, naming the premise and its status ("InduceExact: Output projects only from Checked results (Derive Staged2 is InvalidInput)"), and an InduceApprox `(Output D Representation)` whose Derive is itself an induced machine is refused InvalidInput, for InduceExact and InduceApprox alike ("result ExactAbstraction has no field Representation"; gate in Do 5, mutant output_induced_accepted).
- **Do 4a, make_tables.py (cc791f0).** The `(Pairs P)` refusal of wx-bvtable is classified as a contract-engine GAP; memory_goals rows 83-89 are no longer UNCLASSIFIED (doc04 table: 0 UNCLASSIFIED; doc03 keeps its 15 pre-existing UNCLASSIFIED rows, unchanged).
- **Do 4b, reasons (model.c, 4660edb).** A Cases-row refusal and a Body map's Eq width mismatch now name the BitVectors reason (bv_why) or the Eq reason (logic_why), instead of an empty reason or "not total". A stale Eq reason is cleared before each Body evaluation.
- **Do 5, gates and mutants (04df0ec)**, two run-all steps (tools/dcalc-run-all.sh): wx_small_gates, wx_small_mutants.
- No ex1 module or request name appears in the code (U1).

## Do 1: first refusals at the start commit

final_ex1_accounting.tsv (columns start_status, start_reason) lists them, from the committed e2e outputs of b3098f5 (posted as hive progress at 16:20):

| ex1 row | request | document | first refusal at b3098f5 |
|---|---|---|---|
| 7 | Staged2Machine | Refuted | Unsupported: the (Output D Representation) form is evaluated only on a (Use Hyperseed) module (M7) |
| 39 | ColdStore | Checked | Unsupported: a bare Representation name (RoundedTV20) is not evaluated; only (Output D Representation) is (library Core/M2) |
| 40 | ColdStoreGrid | not stated | the same, for Grid10x7 |
| 41 | (InduceApprox RoundedTV20 (Horizon (Steps 4))) | Checked | the same, for RoundedTV20 |

## Do 5: gates and mutants

- run_small_gates.py, fixtures small_induce.metta (12 requests) and small_bvwidth.metta: 36 checks, both modes, PASS. Beyond release the bare form gives the Representation's own code classes (structural check of Subject and Blocks); a non-Representation name is InvalidInput naming its kind; InduceExact Output is Checked without Hyperseed; an Output from an induced machine or an undeclared name is InvalidInput; the Do 4b width reasons are named. In release the bare form and the non-Hyperseed Output keep their start-commit refusals.
- run_small_mutants.py: 1 control + 7 source mutants, each caught by the gates: bare_nonrep_accepted, wrong_carrier, output_induced_accepted (the three the order names), bare_answered_in_release, output_needs_hyperseed, cases_row_reason_dropped, body_eq_reason_dropped.
- Both are run-all steps (wx_small_gates, wx_small_mutants).

## Do 6: e2e, byte-diff, run-all

- e2e regenerated with the head binary (e548301): e2e_fresh PASS, 0 of 18 committed files stale. before_after_e2e.txt compares every document and mode with the start commit: 4 rows change, all ex1 beyond (rows 7, 39, 40, 41, as above); every other document and mode has the same counts. ex1 beyond: Checked 17, InvalidInput 3 -> 4, Refuted 9, Unsupported 32 -> 31.
- final_ex1_accounting.tsv (account_ex1.py): row 7 DIFFERS FROM DOCUMENT (InvalidInput vs Refuted; cause: row 6 Staged2, with the PROPOSED `(Until (Steps 2))` form, is InvalidInput at the start commit, "Refine: field 2 is not (Preserve Encoding), (Until Stable) or (Under Law)", while the document answers it Checked); rows 39-41 not answered (Representation outside the M2 fragment: GentleMemory's Machine Report is not admitted beyond release). 0 rows equal the document, so no new answer to compare.
- Byte-diff, start binary (b3098f5) vs head binary (04df0ec; e548301 changes no code), every tracked .metta, both modes: 694 outputs, 3 changed, 0 only before, 0 only after. Two are the new fixtures of this task (small_bvwidth, small_induce, beyond: their requests are refused at the start and answered or given a reason at head). The third is ex1 belief_memory.metta beyond: in the first result it hit metta_bytediff.py's 300 s timeout on both binaries and was not byte-compared (review 1). It is now run to completion with no timeout by bytediff_notimeout.py (same output format and file name; 301-350 s per binary over two reruns, same bytes both times; rc 0 on both), spliced into the two run directories and compared with metta_bytediff.py compare. Complete outputs: same EXIT, same 64 lines, same stderr; exactly 4 stdout lines differ, request rows 7 and 39-41, the rows listed in the before/after table. Every other row's output, including its full proof text, is byte-identical.
- run-all on e548301, launched with toolchain/env.sh sourced: run 2 (19:33-20:41, log work/tmp/wxs/runall.log): `dcalc-run-all: PASS`, rc=0, 64 resource-timed steps all exit 0 (sum of step wall times 68 min), cetta_smoke rebuilt (cache MISS) and passed. Run 1 (same head, log runall1_fail.log) failed only at cetta_smoke ("repository 'cetta' does not exist": the cetta submodule was not initialised in this new worktree, as in wx2), and the two m5 steps that need it were skipped; I initialised the submodule at pin 4c285a9 and reran with no code change.

## Review 1

reviewer.sol: the byte-diff was not complete, because ex1 belief_memory.metta beyond timed out (300 s) on both binaries, so A6 and U2 rested on the e2e status/reason extraction for that file. Fixed: tests/dcalc/wx_small/bytediff_notimeout.py runs that file on both binaries with no timeout. Its complete outputs differ in exactly request rows 7 and 39-41 (see Do 6). A6 and U2 now cite the complete byte-diff. No engine code changed.

## Self-check

Order items (projects/mettadinc/orders/2026-12-16-mettadinc-wx-small.md, A1-A6 in the order of its Do steps 1-6), against head:

| Item | Status | Evidence |
|---|---|---|
| A1 first refusals of ex1 rows 7, 39-41 at the start | done | Do 1 table; final_ex1_accounting.tsv start columns; hive progress 16:20 |
| A2 bare Representation name in InduceApprox induces on its own carrier; non-Representation names refused precisely | done | 14904e3, aff9428; gates (Subject/Blocks shape; kind named for Machine, Derive, Map, undeclared); mutants bare_nonrep_accepted, wrong_carrier |
| A3 InduceExact (Output D Representation) outside (Use Hyperseed) | done | 0f2cd6c; gate Checked without Hyperseed beyond release; mutants output_needs_hyperseed, output_induced_accepted; ex1 row 7 now reaches its premise (InvalidInput, listed) |
| A4 make_tables.py Pairs rule; Cases-row and Eq width refusals name the BitVectors reason | done | cc791f0 (doc04 0 UNCLASSIFIED, mg 83-89 GAP); 4660edb; gates small_bvwidth; mutants cases_row_reason_dropped, body_eq_reason_dropped |
| A5 gates, the 3 required mutants (+4), runner in run-all | done | 36 checks PASS; 1 control + 7 mutants PASS; run-all steps wx_small_gates, wx_small_mutants |
| A6 e2e regen, before/after table, run-all with env.sh, byte-diff of every tracked .metta in both modes | done | e2e_fresh PASS; before_after_e2e.txt (4 changed rows); byte-diff 694 outputs complete (belief_memory beyond rerun with no timeout after review 1), 3 changed: the 2 new fixtures and ex1 beyond rows 7, 39-41; run-all run 2 PASS, 64/64 steps exit 0 (run 1 failed only cetta_smoke: uninitialised submodule, env fix, no code change) |
| U1 a row answered by special-casing example names | not the case | added src/tools lines contain no BeliefMemory, GentleMemory, Staged2, RoundedTV, Grid10x7, ColdStore or belief_memory |
| U2 an existing answer changes without being listed | not the case | byte-diff of complete outputs: only the 2 new fixture outputs and ex1 beyond rows 7, 39-41; e2e: only ex1 rows 7, 39-41 (all listed); no Checked or Refuted answer changed |

Standing checks:
- Committed, git status clean on hive/t-2026-12-16-mettadinc-wx-small (work/wxs-wt). Not pushed: the order says never push.
- Checksums: `git diff b3098f5..HEAD -- docs/e0` is empty, so no checksummed file changed.
- Credit: the new code is ours (marked T-SMALL / wx-small). Expected values come from Ben's doc03 (doc_expected.tsv, unchanged).
- No notes or chat text in the repo: only code, fixtures, tables, scripts and this REPORT.md. Lane notes and logs stay in work/tmp/wxs.
- Full test suite run: run-all on e548301 (the code head; the later commits add only REPORT.md, the accounting and the review-1 byte-diff script bytediff_notimeout.py, no engine code).
- Numbers from final runs only: e2e, before/after, accounting and run-all on e548301; byte-diff (incl. the no-timeout belief_memory rerun) and gates/mutants on the 04df0ec binary, whose code equals e548301.
