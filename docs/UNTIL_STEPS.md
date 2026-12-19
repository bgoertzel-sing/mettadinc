# Refine (Until (Steps k)): the staged partition (beyond release)

Worked examples step 14 (T-RESIDUE). Built beyond release only (`--beyond-release`). Release 1 is unchanged: there, `(Until (Steps k))` is still InvalidInput ("Refine: field 2 is not (Preserve Encoding), (Until Stable) or (Under Law)").

## Source (Ben's documents)

- doc03 section 3.13 (proposed registry additions): "Refine with (Until (Steps k)), which returns the staged partition."
- doc03 registry table, argument `Refine Until`: "type stable-or-horizon, default Stable. Stable, or (Steps k) for the staged partition P_k, which need not be update-compatible".
- doc03 ex1 text: "A planner that looks h events ahead needs only the staged partition P_h, agreement through horizon h, which has 17, 68 and 144 classes for h = 1, 2, 3. These partitions are snapshot summaries rather than machines. Staged2Machine is Refuted on the update obligation with the pair ((0, 0), (0, 1)) and the action pos".
- ex1 bundle: `ex1_oracle.py` computes P_h as `refine_counts(..., max_rounds=h)`, and the update witness as `ex1lib.update_witness`.

## Semantics

`(Refine Rep (Preserve Encoding) (Until (Steps k)) [(Under Law)])`:

1. P_0 is the same initial partition as for `(Until Stable)`: states start together when their observations and codes are at distance 0.
2. One round is the round of `(Until Stable)`: x and y stay together when they are together now and, for every action a, T_a x and T_a y are together.
3. P_k is P_0 after k rounds. If a round changes nothing, the partition is stable and later rounds are skipped (P_j = P_r for j >= r).
4. The value is `(Refinement (Representation D) (Partition ...) (Until (Steps k)) (Classes c) [(Ledger ...)])`. The status is Checked when the cross-check passes.
5. `(InduceExact (Output D Representation))` on a staged partition checks that it is closed under the actions. If it is not, the answer is Refuted on the Update obligation with the canonical witness: the least same-block pair in carrier order, then the first action, in declaration order, whose successors fall in different blocks (as `ex1lib.update_witness`). A partition from `(Until Stable)` is always closed, so its answers do not change.

## Rules that are ours

- k must be an integer literal from 0 to 4096, the same bound as `(Horizon (Steps h))`. A symbol, variable, fraction, negative number or larger number is InvalidInput.
- The certificate `(Kind StagedRounds)` with `(Rounds r)` and `(ClassesByRound c0 c1 ... cr)`.
- The cross-check is independent of the rounds: x ~ y exactly when P_0 agrees on T_w x and T_w y for every word w of length up to r. The status is Checked only if this check runs and agrees, and only if the result refines P_0. The check runs when the number of words up to length r is at most 4096. Above that, the answer is not Checked, because the replay flag is off.
- The fields `(Until (Steps k))` and `(Classes c)` in the value.
- A machine with Merge ports answers Unsupported for `(Until (Steps k))`. The staged form with merge congruence is not written in the documents.
- The `Refuted` envelope of InduceExact (Output ...) uses `(Refutation (Obligation Update))`, with `(UpdateWitness (Pair x y) (Do a) (Results T_a x T_a y))` as its witness.

## Expected (doc03 ex1, Table 8)

- `Staged2` = `(Refine StatusOnly (Preserve Encoding) (Until (Steps 2)))`: Checked, 68 classes (classes by round 3, 17, 68).
- `Staged2Machine` = `(InduceExact (Output Staged2 Representation))`: Refuted, pair ((0, 0), (0, 1)), action pos.

Gates: `tests/dcalc/wx_residue/run_until.py`. Mutants: `tests/dcalc/wx_residue/run_until_mutants.py`.
