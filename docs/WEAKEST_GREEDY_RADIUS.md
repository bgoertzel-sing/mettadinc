# WeakestWithin: Greedy search and the Radius defect kind (T-EX1-WEAKEST)

Beyond release only (`dc_eval_beyond_release()`). Release mode is unchanged: there
`(Search Greedy)` and `(Kind Radius)` are still refused as outside the M2 fragment.
Marks: **doc** = stated in the source documents; **ours** = a choice the documents leave open.

Sources: doc03 = `docs/e0/docs/03_four_worked_examples/mettadinc_worked_examples.txt`;
oracle = `.../validation_bundles/ex1_belief_memory/ex1_oracle.py`;
bundle = `.../validation_bundles/ex1_belief_memory/belief_memory.metta` (its listing is reprinted in
doc03 from l.3205, with page breaks shifting the offset: bundle l.143 = doc03 l.3361);
spec = `docs/e0/docs/01_language_specification/mettadinc_language_spec.txt`.
W05: the W05 document has no lines on greedy search, radius, dominating sets or centers
(grep for greedy|radius|weakest|dominat|centers); nothing is cited from it.

## Shared rules
- spec l.1920-1921: WeakestWithin answers Representation, Partition, Weakness, Defect,
  Optimality; only Within and Under are required. **ours (beyond)**: `(Kind k)` defaults to
  Behavioral and `(Search s)` to Exhaustive, so bundle l.144 (doc03 l.3362; no Kind field) is
  admitted.
  Release still requires both fields, as before. Reason: bundle l.144 is the form the document
  runs, and Behavioral/Exhaustive are what release already means when the fields are given.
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
  (the oracle's gain |A||B| is the uniform-law gain). Reason: one formula keeps the Greedy and
  Exhaustive weaknesses comparable, and it gives the document's 1187/16384. The law must be a
  declared uniform law on the state carrier; a non-uniform law is refused, as for Exhaustive (the
  module reader admits only `(Uniform)`). No 10-state cap, since greedy does not enumerate
  partitions; the M2 table limit of 256 states applies.
- Result: Optimality Unknown (no lower bound); the defect is the certified diameter of the
  returned partition. Evidence: `(Certificate (Kind GreedySearch) (Linkage Complete) (Merges m))`
  plus the usual Prefixpoint kernel. **ours**: this shape is invented (the documents give the
  greedy result but no evidence form). Reason: it follows the existing `(Certificate (Kind ..) ..)`
  pattern of dcalc evidence and names what a reader needs to replay the search: the linkage rule
  and the number of merges (n - classes).
- Refused: Greedy with Kind Radius, or with (Objective Codes): Unsupported.

## Radius defect kind, `(Kind Radius)`
- doc03 l.901-913: the radius kind is a minimum dominating set: choose centers so every state
  lies within the bound of some center; 10 centers at 1/5 (9 refuted), 12 at 6/35, 10 at 1/4,
  4 at 1/3, 2 at 1/2. Proposed form bundle l.148-150 (doc03 l.3366-3368, `; PROPOSED Kind`).
- Measure (doc): for centers C and an assignment of each state to a center, the radius defect
  is max_x d_beh^g(x, c(x)), the behavioral distance with the request's discount (spec l.1513-1515,
  Definition 4.15: radius = max_x d(x, r(qx))).
- **ours**: each state is assigned to its nearest center, ties to the first center in state
  declaration order; the classes are the states sharing a center. Centers are listed in
  declaration order. The answer reports `(Representatives c1 ...)` and `(Codes k)`. Reason: the
  documents give the centers and the measure but not which center a state belongs to, and the
  classes need one. The nearest center gives each state its smallest distance, so the reported
  defect is the least radius these centers allow (and within the bound, since every state is
  covered). First in declaration order makes the assignment and the listing deterministic and
  independent of the order the solver's model lists centers in; it is the same tie rule the
  Greedy order uses.
- Objective: only `(Objective Codes)` (fewest centers) is admitted with Radius (bundle l.150,
  doc03 l.3368);
  Radius without it, or with Greedy, is Unsupported with that reason.
- Lowering (doc03 l.903-912, oracle l.365-385): one variable per candidate center; per state a
  clause of the centers within the bound of it; a sequential-counter (Sinz) encoding of
  "at most k centers". **ours**: an upper set from greedy set cover (most uncovered states,
  ties to the first), then the SAT solver lowers k while the CNF is satisfiable; each model is
  checked in C to cover every state within the bound. The lower bound is a refutation of k-1
  that cake_lpr replays (the existing pinned CaDiCaL/cake_lpr backend, ops_sym.c).
  Reason: the documents fix the lower-bound obligation (a refutation of one center fewer) but not
  how a k-center set is found. Greedy set cover gives a valid cover at once, so the solver only
  steps k down from it (each step one at-most-(k-1) call) instead of searching up from 1. Each
  model is checked in C to cover every state; the greedy set is a cover by construction.
- The reported center set is the last cover found: the solver's last satisfiable model, or the
  greedy set itself when k-1 is refuted at once; it is relisted in declaration order. At 1/5 it
  is (0,0) (0,2) (0,7) (2,0) (2,1) (2,4) (3,12) (7,0) (8,7) (11,3);
  doc03 l.912-913 quotes another optimal set, (0,0) (0,2) (0,8) (1,2) (2,0) (3,11) (4,2) (7,8)
  (8,0) (11,3). A minimum dominating set is not unique and the document says "One optimal set",
  so this is not a divergence: the row's answer is the count 10, the cover check and the replayed
  refutation of 9. The pinned solver is deterministic, so in our runs (gates, e2e, the reviewer's
  re-run) the same request gave the same set.
- CNF size: dcalc's refutation of 9 has 2552 variables / 5094 clauses; doc03 l.912 says 2479 / 4940.
  Ours is the full Sinz counter, 256 center variables + 255 x 9 registers + 1 constant-true
  variable of the shared CNF writer = 2552. The document does not give its encoding details; 2479 = 256 + 247 x 9
  fits a counter with 247 rather than 255 register rows and no constant variable, and the clause
  counts differ along with the registers. Both
  encode the same "at most 9 centers"; the replayed refutation is of our CNF, and its sha256 is
  rebuilt by the weaklib Radius replay.
- **ours**: the evidence shape `(Certificate (Kind CoverRefutation) (Centers k) (Refutes (Centers
  k-1)) (Encoding SequentialCounter) (Variables v) (Clauses c) <proof>)` is invented (the documents
  describe the refutation, not a form). Reason: same `(Certificate (Kind ..) ..)` pattern as the
  other dcalc certificates, carrying the encoding and the sizes a reader needs to rebuild the CNF
  and check the replayed proof.
- Optimality Checked only with that replayed refutation. With no backend configured the
  request is Unsupported (reason: the lower bound needs a proof backend).
- InduceApprox `(Representatives (Choose (Output D Representatives)))` (bundle l.151-153,
  doc03 l.3369-3371): the representative of each class of `(Output D Representation)` is the center listed by D. D
  must be Checked and name the same derive; anything else is InvalidInput.
