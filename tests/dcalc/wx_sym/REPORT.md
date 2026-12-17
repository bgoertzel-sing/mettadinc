## Summary

Asked: worked examples step 7 (T-SYM) -- make the M3 symbolic engine answer the nine ex2 (AccessPolicyFixed) requests it refused, matching Ben's expected answers in doc 2 (sec. 4.7 Table 10), every new symbolic Checked carrying an LRAT proof replayed by cake_lpr, no ex2-specific code, refusals that remain precise with named limits.

Answer: all nine rows now give Ben's answers, in both modes, with no ex2 names in the code. CheckNow AssignmentsOnly is Refuted at (0, 32), read(alice). WholeInterface and LiveInterface are Checked and discrete: 2^40 classes, and 38,418,640 reachable, with 40 read-off proofs each. BobSlice is Checked: 2^17 states, 34 of 80 actions acting, with its proof. Defects BobOnly is 0, 1, 1. InduceExact BobOnly is Refuted at (0, 512), (assign bob staff). CheckBehavioral BobOnly is Refuted at (131072, 131584), (revoke bob staff). BobQuotient has 114,250 classes after 11 rounds, and BobLiveQuotient has 1160 classes over 1528 reachable cone configurations. The other six ex2 rows are byte-identical. The work is five general mechanisms, each behind a named limit and each with gates and mutants. The independent replayer also re-checks all 14 Checked and Refuted ex2 answers. This is new in replay_sym_wx.py: the first run-all showed that replay.py could not check them, and that is now fixed. It does not recompute LiveInterface's reachable count. Open: whether these answers should stay in release mode as well. The symbolic engine has no mode split and ex2 gave release = beyond before; I kept it that way (decision D1 below).

## What changed (src: ops_sym.c only; tests: wx_sym/, replay_sym_wx.py, replay_sym.py dispatch, families ex2 expectation; commits on hive/t-2026-12-16-mettadinc-wx-sym, start fd80df5)

| commit | cause (ex2 rows) | mechanism | named limits |
|---|---|---|---|
| 0ea8cf5 | CheckNow wider than 12 bits (CheckNow AssignmentsOnly) | projection encodings (Gather/Slice of distinct state bits): non-constant fibers = exists-quantified observation bits; least witness pair agrees with the enumeration path; Gather added to the 5 symbolic evaluators | SYM_NOW_ENUM_MAXW 12, SYM_NOW_PROJ_MAXW 30 |
| d3f4e32 | InduceExact/Defects not implemented (BobSlice, Defects BobOnly, InduceExact BobOnly); class limit (CheckBehavioral BobOnly) | projection encodings decided by BDD supports; Checked = one two-copy CNF (same code; an observation or an updated code bit differs) proved by cadical, replayed by cake_lpr; Refuted = least pair (least x, least y, first label) replayed on the concrete evaluator; behavioral claims past the partition: refutation only, by words up to depth 2, never Checked | SYM_BEH_REFUTE_DEPTH 2 |
| ef496d7 | MinimizeForQueries class limit / reach carrier (BobQuotient, BobLiveQuotient) | observation cone (supports closed under updates) proved an exact projection (same CNF shape); 2^K cone configurations enumerated, Moore rounds, independent stability self-check; on a reach carrier the reach machine must preserve the cone, scope = closure of the projected start | SYM_CONE_ENUM_MAXW 18 |
| e9d1e5c | cone wider than 18 bits (WholeInterface, LiveInterface) | discrete quotient: one read-off test per cone bit (word + observation bit = state bit or its negation), found by a beam over a shortest-path bound, each proved by cadical + cake_lpr; reach count by a BDD fixpoint (images by cofactors on the moved bits) with a closure self-check | SYM_READOFF_DEPTH 6, SYM_READOFF_BEAM 16, SYM_IMG_MAXMOVE 12 |
| ed7ad8a | replay.py could not check 8 new answers (found by run-all #1, families) | tests/dcalc/replay_sym_wx.py: independent replay of projections, read-off tests and cone enumerations (section below); families ex2 expectation; run_replay_neg.py | none (spot checks: SPOT = 4096 states) |

Every refusal past a limit names the limit (e.g. "the observation cone has 20 state bits; cones wider than SYM_CONE_ENUM_MAXW = 18 bits are not enumerated, and the quotient is not shown discrete: no read-off test for state bit 1 with words up to SYM_READOFF_DEPTH = 6"). Without a pinned proof backend every new Checked degrades to Conditional with TrustedBackend (existing M3 policy), never to Checked.

## Decisions (left open by the order; mine)
- D1 modes: the symbolic engine has no release/beyond split and ex2 already answered release = beyond at fd80df5 (step 1 accounting); the new paths answer in both modes. If release must keep the old refusals, a one-line dc_eval_beyond_release() guard at each of the 4 entry points restores them.
- D2 behavioral claims past the partition engine are refutation-only (bounded words); a behavioral Checked there would need a proof the step does not have, so the answer is Unsupported with SYM_BEH_REFUTE_DEPTH named.
- D3 InduceExact refutes on the first failing obligation in the M0 order (Current, then Update), witness = least pair, matching Ben's (0, 512) and the M0 enumeration convention.

## Independent replay (added after run-all #1)

The first run-all (90-minute cap, rc 124 after 63 of 65 steps) failed one step, families. That step replays ex2 through tests/dcalc/replay.py, which rejected 8 of the new answers: Gather was outside the replayer's fragment, and it had no replay for InduceExact, Defects, read-off tests or cone enumerations. A new Checked that the independent replayer cannot check is not finished, so this step adds tests/dcalc/replay_sym_wx.py. It is stdlib only and shares no code with src/dcalc. Map bodies are evaluated bit-sliced, with one big int per state bit over all states at once. It is called from replay_sym.py.
- Projections (InduceExact, Defects): it replays every witness pair (Current, Update, Behavioral) on plain integers. It checks the Proof form, that Encode is the stated bit projection, and that States = 2^bits. It spot-checks both obligations on 4096 random fibre pairs.
- Read-off tests (WholeInterface, LiveInterface): it checks one test per cone bit, each carrying its Proof, and spot-checks each test on 4096 random states. On the full carrier it checks Classes = 2^40. Not recomputed: the reachable count of LiveInterface (38,418,640, a BDD fixpoint over 2^40 states). The replay only checks that it lies in [1, 2^40].
- Cone enumerations (BobQuotient, BobLiveQuotient): it spot-checks cone closure and observation support. It enumerates all 2^17 configurations, recomputes the reach scope by breadth-first search and recomputes the Moore rounds. Classes, Rounds, ConeConfigurations, ReachableConeConfigurations and the acting-action count must all agree.
- ex2: 14 replayed, 1 not Checked/Refuted (the Unknown row), 0 failed (about 12 s). Without the proof backend: 6 replayed, 9 not Checked/Refuted, 0 failed. families/run_families.py now expects these exact lists. Like the existing M3 replay, it checks Proof forms by format, checker, generator pin and CNF sha256. cake_lpr is rerun on stored proofs only under DCALC_PROOF_STORE; the wx_sym gates rerun it on every CNF/LRAT.
- tests/dcalc/wx_sym/run_replay_neg.py (run-all step wx_sym_replay_neg): 1 control and 14 corrupted answers (classes, rounds, reach count, cone bit, read-off polarity, read-off class count, a missing proof, witness pairs, a zeroed defect, projection bits and states, the CheckNow pair). Each corrupted answer must fail replay.

## Before / after (e2e, tests/dcalc/wx_sym/before_after_e2e.txt)

| document | mode | before (start fd80df5) | after (this branch) |
|---|---|---|---|
| ex2 | release | Checked 2, Refuted 3, Unknown 1, Unsupported 9 | Checked 8, Refuted 6, Unknown 1 |
| ex2 | beyond | Checked 2, Refuted 3, Unknown 1, Unsupported 9 | Checked 8, Refuted 6, Unknown 1 |

18 changed rows (ex2 rows 7-15, both modes), all equal to doc03 Table 10; ex1, ex3, ex4, mg, ls and wx unchanged.
Measured cost per ex2 row, beyond mode (tests/dcalc/wx_sym/ex2_row_cost.tsv): the new rows take 0.01-4.5 s. Peak RSS is 630 MiB on BobSlice, BobQuotient and BobLiveQuotient, which is cake_lpr's heap (cake_lpr alone on the BobSlice CNF, 16,976 vars and 52,059 clauses: 634 MiB). dcalc itself stays under 190 MiB.

## Self-check

Order items (projects/mettadinc/orders/2026-12-16-mettadinc-wx-sym.md, A1-A6 in the order of its Do steps), against head:

| Item | Status | Evidence |
|---|---|---|
| A1 first refusal of each of the 9 rows + Ben's expected answer | done | step-1 accounting (hive progress 23:04; step1_accounting.tsv); doc_expected.tsv rows ex2 7-15 (doc03 Table 10) |
| A2 InduceExact/Defects symbolic | done | d3f4e32; BobSlice Checked (proof replayed), Defects 0/1/1, InduceExact Refuted (0,512) |
| A3 limits: named constant, measured time+mem, precise refusal | done | SYM_NOW_ENUM_MAXW/SYM_NOW_PROJ_MAXW/SYM_BEH_REFUTE_DEPTH/SYM_CONE_ENUM_MAXW/SYM_READOFF_DEPTH/SYM_READOFF_BEAM/SYM_IMG_MAXMOVE; refusals name them (gates); ex2_row_cost.tsv |
| A4 reach-carrier machines; CheckNow >12 bits | done | ef496d7 (BobLiveQuotient 1160 classes), e9d1e5c (LiveInterface 38,418,640), 0ea8cf5 (CheckNow Refuted (0,32)) |
| A5 gates + mutants (silent limit widen, skipped reach obligation, symbolic Checked without replayed proof) + runner in run-all | done | f0a2c81; gates re-check every CNF/LRAT with cake_lpr; 1 control + 10 mutants PASS (383 s); independent replay replay_sym_wx.py + run_replay_neg.py (1 control + 14 corrupted answers) PASS in 72 s, commit ed7ad8a; run-all steps wx_sym_gates, wx_sym_mutants, wx_sym_replay_neg |
| A6 e2e regen, before/after, run-all with env.sh, byte-diff of all tracked .metta both modes | done | run-all #2 at head ed7ad8a with env.sh sourced: rc=0, 68 steps, dcalc-run-all: PASS (02:46-03:58, wall ~72 min); 2d02705 (e2e regen), 9350b1a (before/after); byte-diff 702 outputs complete: 11 changed = ex2 beyond+release, 8 new wx_sym fixture outputs, belief_memory beyond (start TIMEOUT at 300 s; no-timeout rerun bytediff_notimeout.py: identical, 65/65 lines) |
| U1 a row answered by special-casing example names | not the case | added src/tools lines contain no ex2 name (alice, bob, AccessPolicy, SoDWatch, ClerkWatch, Hygiene, staff, clerk, WholeInterface, LiveInterface): 0 hits |
| U2 a symbolic Checked where the table says Refuted, or a Checked without a replayed proof | not the case | all 18 changed rows equal doc03; gates fail any Checked whose named CNF/LRAT is missing or not VERIFIED by cake_lpr; mutants proof_skipped_* caught; replay.py (dispatching to replay_sym_wx.py) replays all 14 Checked/Refuted ex2 answers (0 failed); without a pinned backend, Conditional (TrustedBackend) |

Standing checks:
- Committed; not pushed (the order says never push). Branch hive/t-2026-12-16-mettadinc-wx-sym in work/wxsym-wt, start fd80df5.
- Checksums: `git diff fd80df5..HEAD -- docs/e0` is empty.
- Credit: the new code is ours (wx-sym). Expected values come from Ben's doc03 (doc_expected.tsv, unchanged).
- No notes or chat text in the repo. Lane notes and logs stay in work/tmp/wxsym.
- Out of scope, untouched: DecisionProcess, Statistics, Until Steps, Families. The one families file changed (tests/dcalc/families/run_families.py, ed7ad8a) only updates its stored ex2 expectation to the new answers; no Families code changed.
