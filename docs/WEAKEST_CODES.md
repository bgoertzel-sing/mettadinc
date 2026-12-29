# WeakestWithin: the Codes objective and declared families (T-EX1-FEWEST)

Beyond release only (`dc_eval_beyond_release()`), in `src/dcalc/ops_codes.c` (search) and `src/dcalc/ops_sym.c`
(the coloring CNF). Release mode is unchanged: `(Objective ..)` and `(Family ..)` are still refused there as fields
outside the M2 fragment (InvalidInput, byte-identical to the base binary).
Marks: **doc** = stated in the source documents; **ours** = a choice the documents leave open, each with its reason.

Sources: doc03 = `docs/e0/docs/03_four_worked_examples/mettadinc_worked_examples.txt`;
oracle = `.../validation_bundles/ex1_belief_memory/ex1_oracle.py`; bundle = `.../ex1_belief_memory/belief_memory.metta`
(bundle lines; doc03 reprints the listing from l.3205); spec = `docs/e0/docs/01_language_specification/mettadinc_language_spec.txt`;
registry = the beyond registry entry of WeakestWithin and EncodingFamily (`src/dcalc/registry_beyond_gen.c`).
W05: the W05 document has no lines on codes, colorings, cliques or encoding families; nothing is cited from it.

## Fields
- registry: `(Objective Weakness|Codes)`, default Weakness; `(Family F)` names an EncodingFamily. spec l.1920-1921:
  only Within and Under are required. **doc**
- `(Objective Weakness)` is the default objective written out; it gives the same answer as no Objective field.
- Kind defaults to Behavioral and Search to Exhaustive (as in docs/WEAKEST_GREEDY_RADIUS.md). With `(Kind Radius)` the
  Codes objective is the fewest centers, already in that note; this note is Kind Behavioral.
- **ours (refused)**: Codes with `(Search Greedy)`, and Family with Greedy, Radius or without `(Objective Codes)`, answer
  Unsupported, naming the combination. Reason: the documents only run families with the codes objective (bundle
  l.134-139) and run greedy only with the weakness objective (bundle l.143); nothing says what the other combinations mean.
- An undeclared family name, or a family whose `(Of M)` is not the request's machine, is InvalidInput (a name error).

## Codes objective, no family (bundle l.72-77, l.140-147)
- doc03 l.864-867: two states are in conflict when their behavioral distance exceeds the bound; an encoding within the
  bound is a coloring of the conflict graph; the fewest codes is its chromatic number. **doc**
- doc03 l.867-871: the defect of the returned partition is always certified; optimality is Checked only with a lower
  bound: a clique of pairwise conflicting states, or a refutation of one code fewer. **doc**
- doc03 l.873-877, oracle l.269-283: the refutation CNF has one variable per state and code, a clause per state "some
  code", a clause per conflicting pair and code "not both", and units giving the clique states the first codes. **doc**
  dcalc writes these clauses in that order, plus the constant-true variable and its unit and the goal unit that every
  dcalc obligation carries (ops_sym.c `cnf_init`, `sym_prove`): one variable and two clauses more than doc03's counts.
  **ours**, reason: it reuses the replayed proof pipeline of the other symbolic obligations unchanged.
- Distances: the behavioral distance with the request's discount, unbounded horizon, as for the weakness objective.
- Search (**ours**; the documents give the problem and the certificates, not a search):
  1. a clique by branch and bound with greedy-coloring bounds (Tomita style), capped at 2e7 nodes. If the cap is hit the
     clique may not be a largest one; that only weakens the bound, it cannot make an answer wrong (the clique is checked
     pairwise before use). Reason: exact and fast at 256 states on the ex1 graphs.
  2. an upper bound by DSATUR (ties to the larger degree, then the first state).
  3. while codes > clique size: ask CaDiCaL for a coloring with one code fewer (the CNF above). A model is checked
     structurally (every state coded, no conflicting pair shares a code) and replaces the coloring. When the solver says
     unsatisfiable, the same CNF is proved with LRAT and checked by cake_lpr (the pinned pipeline, guide s1.8).
  The answer is Checked when codes = clique size (certificate `ConflictClique`) or the refutation is verified
  (certificate `ColoringRefutation`, with the CNF sha256). With no checker configured (no DCALC_CAKE_LPR) but the
  pinned solver present (CaDiCaL 3.0.1, binary sha256 equal to DCALC_CADICAL_SHA256), the solver's "unsatisfiable" for
  k-1 codes gives Conditional: `(Optimality Conditional)`, certificate `SolverRefutation` with `(Replayed False)`, and
  `(Assumptions (TrustedBackend cadical 3.0.1 SAT "<CNF sha256>"))`. **doc**: Table 8 caption (doc03 l.1070-1071), l.1106-1107,
  l.1131-1132; the assumption follows the form of Table 9's caption (l.1507). Every other gap (no solver, an unpinned or
  different solver, a checker that is configured but unpinned, different or failing) is Unsupported with the reason.
  **ours**, reason: a configured checker that fails is a broken pipeline, not an unreplayed proof, so it never falls back
  to Conditional; a clique-certified answer needs no backend and stays Checked.
- Which optimal coloring is returned: the last model of the pinned solver (or DSATUR when it already meets the clique).
  **ours**. Reason: doc03 quotes no 21-code partition, only the count; any coloring with the certified count is an
  optimum, and the pinned solver makes it deterministic.
- Answer: `(WeakestPartition (Representation D) (Partition ..) (Codes k) (Weakness w) (Defect (Interval d d)) (Bound b)
  (Kind Behavioral) (Under law) (Objective Codes) (Optimality Checked))`. Codes and Objective are **ours** (spec
  l.1920 lists Representation, Partition, Weakness, Defect, Optimality; the count is what the request is about).
  Evidence: the certificate above (with the clique states) and the usual Prefixpoint kernel. **ours** shapes, reason:
  they follow the `(Certificate (Kind ..) ..)` pattern and name what a replay needs.

## Declared families (bundle l.130-139)
- doc03 l.926-928: declared families are searched exhaustively, so optimality within a family is Checked; CountBuckets
  has 32768 tied bucketings, best 49 codes with buckets [0] [1] [2] [3,4] [5,7] [8,10] [11,15]; TVGrids has 1600
  rounding grids, best 43 codes at tenths in strength and sevenths in confidence. **doc**
- `(IntervalProduct C C (Tied True))`: every way to cut the ordered carrier C into consecutive intervals, the same cuts
  on both components of the states (which must be pairs over C). Codes = classes of (interval of p, interval of n).
  Order (oracle l.403-411): member number i cuts after element j when bit j of i is set. **doc (oracle)**
  `(Tied False)`, or two different carriers: Unsupported. **ours**, reason: these families have 2^30 members at ex1 size, too many to enumerate, and
  we never claim fewest from a search that skipped members.
- `(RoundedGrid (m1 lo1 hi1) (m2 lo2 hi2))`: for each g1 in lo1..hi1 (outer) and g2 in lo2..hi2 (inner), the encoding
  x -> (floor(g1 m1(x) + 1/2), floor(g2 m2(x) + 1/2)). Rounding half up is ex1lib.py `rnd` l.279-280 and the integer
  formulas of tv-grid-20 (doc03 l.617-621); the order is oracle l.416-418. **doc (oracle)** The maps must be declared
  maps from the machine's states to nonnegative rationals.
- The answer is the first member in that order with the fewest codes whose defect is within the bound (oracle: strict
  improvement). It adds `(Member (Buckets (Interval a b) ..))` or `(Member (Grid (m1 g1) (m2 g2)))` and `(Family F)`;
  evidence `(Certificate (Kind ExhaustiveSearch) (Family F) (Count members) (Admissible a))`. **ours** shapes, reason:
  the member is the part of the answer doc03 l.927-928 quotes.
- No member within the bound: Unsupported. **ours**, reason: the spec gives no answer form for an empty frontier.

## Downstream
- `(InduceApprox (Output Fewest Representation))` (bundle l.156) needs no change: InduceApprox already takes any premise
  with a Representation output. Its numbers are not stated in doc03; the gate recomputes them from the classes.

## Row 26 (GentleMemory MeasureBehavioral RoundedTV20 (Horizon (Steps 5)))
dcalc answers 1/5. The 6/35 in `tests/dcalc/examples_e2e/doc_expected.tsv` was an inference from the length-five witness
of the (Within 3/20) refutation (doc03 l.817-820), which only shows that some pair is 6/35 apart after five steps, a
lower bound on the horizon-5 defect. doc03 Table 5 (l.807-815) gives 3/20 at h=3 and 1/5 for all horizons, and the
oracle's horizon table (oracle l.189, gentle RoundedTV20, horizons 0-8) has 1/5 at h=5. Decision: dcalc is right; the
expected value is corrected to "value: 1/5" citing that oracle line.
