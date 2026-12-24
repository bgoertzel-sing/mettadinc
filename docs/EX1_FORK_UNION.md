# Fork-union maps in implementation contracts (doc03 ex1 rows 54, 55)

Task t-2026-12-24-mettadinc-wx-ex1-forkunion-wide. Beyond release only (`(Use Contracts)`); release 1 refuses both rows as before.

## What the documents say
- Contract: `d_Y(f^(x^), f(x)) <= L d_X(x^, x) + eta` for all audited x, x^ (doc01 mettadinc_language_spec.tex l.2514-2521).
- `(Subset C p)` restricts a carrier by an admitted predicate (doc01 l.1673-1674).
- Example 1 declares `Triple` (three receipt sets: base, fork 1, fork 2), `Forks` = the triples whose base is contained in both
  forks, and `CleanForks` = the forks whose new receipts are disjoint. `fork-union` counts the union of the two forks; `three-way`
  adds the two fork tallies and subtracts the base tally (doc03 mettadinc_worked_examples.tex l.3275-3300).
- Expected: over all forks Refuted, worst error 6/35, least witness the empty base with both forks {u1}, error 2/15; over
  `CleanForks` Checked with error 0 (doc03 l.983-987 and Table tab:ex1results).

The meaning is the documents'. Only the way a large carrier is handled is ours.

## Rules marked "ours"
1. **A large Product is walked, not tabled.** `Triple` has 64^3 = 262144 elements; the engine tables at most 4096. The Product stays
   refused as a carrier, but its factors are recorded, and `(Subset P p)` evaluates p on each element, in the order a tabled
   Product has (last factor fastest). Reason: the audit needs only the subset. Bound: 262144 (2^18) elements.
2. **Wide carriers.** Such a Subset may have up to 16384 (2^14) elements. Above 4096 it is "wide": it may only be the source of a map,
   the parent of another Subset, an Audit carrier, or the On carrier of a Trivial or Discrete tolerance. Any other use is refused as a
   skipped declaration. Reason: other parts of the engine build n x n tables on a carrier.
3. **Above a bound the request is Unsupported.** Nothing is sampled or truncated.
4. **Output distances are computed once per pair of map values.** Speed only: the audit order, and so the witness, is unchanged.

## Gates
`tests/dcalc/wx_ex1fork/run_ex1fork.py` recomputes the expected status, pair count and witness of every request with separate Python
code, on a canary that uses other names than doc03, and on rows 54 and 55. `run_ex1fork_mutants.py` holds the mutants.
