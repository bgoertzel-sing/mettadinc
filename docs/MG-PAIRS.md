# MG-PAIRS: CheckImplementation restricted by (Pairs P) (t-2026-12-22-mettadinc-wx-mg-pairs, beyond release only)

## Source
- doc04 field table, l.3745-3750: `Implementation Pairs` is optional, type ref:Map, "a map from ordered audit
  pairs (x-hat, x) to Bool; only pairs it accepts are audited ... Without the field every ordered pair of the
  audit carrier is audited, as in the base registry".
- doc04 l.2218-2243 (bundle memory_goals.metta l.757-784): the maps `same-stimulus` (Cases) and `near-boundary`
  (Body, calls same-stimulus and gi-of), From `(Tuple S S)` with S the 6-tuple state, To Bool; the five
  Implementations OrderSwapFloor/Damped/Settled and NearBoundaryFloor/Damped carry `(Pairs ...)`.
- doc04 l.2274-2289 (section 10.3): the expected verdicts, recorded in examples_e2e/doc_expected.tsv mg 83-89.

## Semantics (what the engine implements)
Marked (ours) = an engine choice that doc04 leaves open; unmarked = read from doc04 at the cited lines.
Code: src/dcalc/ops_contracts.c l.61-74 (parse), l.158-170 (audit loop), l.180 (evidence).
(CheckImplementation I (Grade L eta)) with I declaring (Pairs P):
1. P must name a declared Map with Cases or Body whose To is Bool; otherwise InvalidInput (the declaration is malformed,
   as for a missing Ideal). (ours: doc04 gives the type ref:Map and To Bool, l.3745-3750; the InvalidInput refusal is ours)
   The From shape is not checked when the module is read. A map whose From does not accept `(Tuple xh x)` for audit
   elements xh, x gives no value at the first pair read, so the request is refused there as Unsupported (rule 2), not
   InvalidInput. This includes From `(Tuple X X)` with X the name of the audit carrier: write the element types instead,
   e.g. `(Tuple Int Int)` for a carrier `(Of Int)`. (ours)
2. For each ordered pair (xh, x) of the audit carrier, in the base loop order (xh outer, x inner; ours, kept from the base loop), P is read at
   `(Tuple xh x)` with the module's map-body logic (dc_eval_map_at_logic: Crisp, or Graded beyond release; ours).
   - True (doc04 l.3745-3750: "only pairs it accepts are audited"): the pair is audited exactly as without Pairs: E(f-hat(xh), f(x)) <= L * D(xh, x) + eta.
   - False (doc04 l.3745-3750): the pair is skipped.
   - no value in this engine, or a non-Bool value: Unsupported, naming P and the pair (never a guess). (ours)
3. Refuted carries the first audited violating pair; the witness is therefore always a pair P accepts. (ours: first in loop order)
4. Checked carries `(Evidence (AuditedPairs k))` with k the number of accepted pairs, not n*n. (ours)
   If P accepts no pair, the answer is Checked with (AuditedPairs 0): vacuous, and visible in the count. (ours)
5. Release mode is unchanged: Pairs is PROPOSED (doc04 l.2231), not in the base registry.
Without Pairs nothing changes (same loop, AuditedPairs n*n).

## Rows
mg 83-89 are exactly the rows whose first refusal before this change is the Pairs refusal (STEP1.md).
