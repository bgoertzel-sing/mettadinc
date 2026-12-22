# WeakestWithin: Greedy search and the Radius defect kind (T-EX1-WEAKEST)

Beyond release only (`dc_eval_beyond_release()`). Release mode is unchanged: there
`(Search Greedy)` and `(Kind Radius)` are still refused as outside the M2 fragment.
Marks: **doc** = stated in the source documents; **ours** = a choice the documents leave open.

Sources: doc03 = `docs/e0/docs/03_four_worked_examples/mettadinc_worked_examples.txt`;
oracle = `.../validation_bundles/ex1_belief_memory/ex1_oracle.py`;
spec = `docs/e0/docs/01_language_specification/mettadinc_language_spec.txt`.
W05: the W05 document has no lines on greedy search, radius, dominating sets or centers
(grep for greedy|radius|weakest|dominat|centers); nothing is cited from it.

## Shared rules
- spec l.1920-1921: WeakestWithin answers Representation, Partition, Weakness, Defect,
  Optimality; only Within and Under are required. **ours (beyond)**: `(Kind k)` defaults to
  Behavioral and `(Search s)` to Exhaustive, so doc03 l.144 (no Kind field) is admitted.
  Release still requires both fields, as before.
- spec l.1586-1590: the defect of a returned partition is always certified; optimality is
  Checked only when the search is exhaustive (or the lower bound is certified).

## Greedy search, `(Search Greedy)` with Kind Behavioral
- doc03 l.930-931, Table 8 l.1093: at 1/5, gentle rule, greedy gives 24 classes with weakness
  1187/16384; status Checked, optimality Unknown.
- Order (doc, oracle l.646-668): complete-linkage agglomeration. Start from singletons. Each
  round, over every pair of live classes A, B whose merged diameter
  max(D(A,B), diam A, diam B) is within the bound, merge the pair with the largest gain |A||B|;
  ties go to the least (min member of A, min member of B), members numbered in state
  declaration order. D(A,B) is the complete-linkage (max) distance.
- Stop (doc, oracle): when no admissible pair remains.
- **ours**: the weakness is sum_B (|B|/n)^2, the same formula the exhaustive search reports
  (the oracle's gain |A||B| is the uniform-law gain). Any declared law on the states is
  accepted as for Exhaustive. No 10-state cap; the M2 table limit of 256 states applies.
- Result: Optimality Unknown (no lower bound); the defect is the certified diameter of the
  returned partition. Evidence: `(Certificate (Kind GreedySearch) (Merges m))` plus the
  usual Prefixpoint kernel.
- Refused: Greedy with Kind Radius, or with (Objective Codes): Unsupported.

## Radius defect kind, `(Kind Radius)`
- doc03 l.901-907: the radius kind is a minimum dominating set: choose centers so every state
  lies within the bound of some center; 10 centers at 1/5 (9 refuted), 12 at 6/35, 10 at 1/4,
  4 at 1/3, 2 at 1/2. Proposed form doc03 l.148-150 (`; PROPOSED Kind`).
- Measure (doc): for centers C and an assignment of each state to a center, the radius defect
  is max_x d_beh^g(x, c(x)), the behavioral distance with the request's discount.
- **ours**: each state is assigned to its nearest center, ties to the first center in state
  declaration order; the classes are the states sharing a center. Centers are listed in
  declaration order. The answer reports `(Representatives c1 ...)` and `(Codes k)`.
- Objective: only `(Objective Codes)` (fewest centers) is admitted with Radius (doc03 l.149);
  Radius without it, or with Greedy, is Unsupported with that reason.
- Lowering (doc l.903-906, oracle l.365-385): one variable per candidate center; per state a
  clause of the centers within the bound of it; a sequential-counter (Sinz) encoding of
  "at most k centers". **ours**: an upper set from greedy set cover (most uncovered states,
  ties to the first), then the SAT solver lowers k while the CNF is satisfiable; each model is
  checked in C to cover every state within the bound. The lower bound is a refutation of k-1
  that cake_lpr replays (the existing pinned CaDiCaL/cake_lpr backend, ops_sym.c).
- Optimality Checked only with that replayed refutation. With no backend configured the
  request is Unsupported (reason: the lower bound needs a proof backend).
- InduceApprox `(Representatives (Choose (Output D Representatives)))` (doc03 l.151-153): the
  representative of each class of `(Output D Representation)` is the center listed by D. D
  must be Checked and name the same derive; anything else is InvalidInput.
