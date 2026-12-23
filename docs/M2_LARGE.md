# M2 table engine above 256 states (T-M2-LARGE)

Beyond release only (`dc_eval_beyond_release()`). Release mode is unchanged: above 256
states the same requests are still Unsupported with the same reason text.
Marks: **doc** = stated in the source documents; **ours** = a choice the documents leave open,
each with its reason.

Sources: doc04 = `docs/e0/docs/04_omega_memory_goals_part1/mettadinc_omega_memory_goals.txt`;
bundle = `.../04_omega_memory_goals_part1/validation_bundle/memory_goals.metta` (bundle lines
are cited as bundle lines); spec = `docs/e0/docs/01_language_specification/mettadinc_language_spec.txt`.
W05 (`05_live_memory_part2/mettadinc_live_memory.txt`) has no lines on a state bound, a table
engine or the evidence memory (grep for 256|729|state bound|table engine; its only "729" is the
event count "1,729" at l.1021); nothing is cited from it. The spec and the CeTTa guide state no
state bound either (same grep, sha256 lines excluded).

## What the documents say
- doc04 l.1161-1165 (s6.2): the evidence memory counts six incidents capped at two;
  "there are 729 states" (bundle l.221 module EvidenceMemory, bundle l.228 `(Product Count Count Count Count Count Count)`; the requests are bundle l.318ff).
- doc04 l.418-419: every Checked result in the guide "comes from exact finite enumeration in
  rational arithmetic". **doc**: so the 729-state rows are meant to be computed exactly, not
  sampled or bounded.
- doc04 l.1304-1306 (row 24): the least witness for MajorityC is the empty memory against one
  supporting and one contradicting report from source c.
- doc04 l.1349-1351 (rows 38-42): MinimizeForQueries gives 2, 5, 5, 5 and 25 classes.
- doc04 Table 5: CountsC behavioral Checked, DistinctR behavioral Refuted, ProtectedR
  behavioral Checked, MinimalAll behavioral Checked (rows 25, 30, 32, 37).

## What we chose (ours)
- **ours**: the bound 256 was an engine guard only (an explicit `n > 256` test before the n x n
  tables), not a storage width: states are `int`/`size_t` indices and pairs are `x*n+y` in
  `size_t`. Nothing narrower than 32 bits holds a state. Reason for keeping a cap at all: the
  tables are n^2 exact rationals (16 bytes each), so memory grows quadratically.
- **ours**: beyond release the cap for graded representation claims (Defects, CheckNow,
  CheckUpdates, CheckBehavioral, CheckTrace on a Representation; `ops_graded.c` g_repr) and
  MinimizeForQueries (`ops_refine.c`) is `DC_M2_BEYOND_MAX_STATES` = 1024. Reason: 1024^2
  pairs x 16 B = 16 MiB per table, about 5 tables per request, far under the 2 GB peak memory
  limit, with 729 inside it. Above 1024 the request stays Unsupported and the reason names the
  cap ("more than 1024 states is outside the M2 table engine").
- The bound only ever guarded the table path. On a crisp Representation, CheckNow and CheckUpdates
  are answered without the n x n tables: they had no 256 bound at base and answer in release at
  300, 1024 and 1025 states, unchanged here (gate `tests/dcalc/wx_m2large`).
- Pair indices in the BFS queues are `int` (x*n+y < 2^20 at the cap), so the cap also keeps them
  far from the 31-bit limit.
- **ours**: release keeps 256 (`DC_M2_RELEASE_MAX_STATES`). Reason: release must not change.
- **ours**: the other 256 guards (BehavioralTolerance, Refine, InduceApprox, WeakestWithin) are
  not in this task's rows and stay at 256 in both modes. Merge-port caps (32/64) are unchanged.
- **ours**: the independent cross-check `dc_g_beh_bfs` (a BFS per source pair, compared with the
  fixed point `dc_g_beh_ref`) used to reset its whole N-entry distance array per source: N^2
  steps, 2.8e11 at 729 states. It now resets only the pairs it visited. Same result, cost
  O(sum of reachable pair sets).
  Not bounded by the cap: the worst case is still N^2 pair visits per action, when almost every pair reaches
  almost every other (about 1.1e12 at 1024 states). The counted memories here saturate, so
  each pair reaches few others and 729 states take seconds. A strongly mixing machine near the
  cap would be answered correctly but could run for hours; there is no time limit in the engine.
- **ours**: certificates are unchanged in shape. At 729 states the Prefixpoint kernel lists every
  nonzero entry x<y, so a behavioral row is several MB of text (up to 9 MB for MinimalAll).
  Reason: the certificate is what a replay checks; shortening it would drop evidence.

## How it is checked
- `tests/dcalc/wx_m2large/run_m2large_mg.py`: a Python model of EvidenceMemory (729 states), written from the
  bundle text, decides each row by Moore partition refinement, a different method from the engine's. The five
  partitions, the five behavioral kernels (every pair) and all witnesses are compared with it.
- `tests/dcalc/wx_m2large/run_m2large.py`: a counter with hand-computed answers at 300 states, at the cap (1024)
  and one above it (1025), both modes, with a peak-memory limit of 2 GiB.
- `run_m2large_mutants.py`: 8-bit successor truncation, a pair decoded mod 256, the cap off by one in either
  direction, and the cap admitted in release must each fail the counter gate.
