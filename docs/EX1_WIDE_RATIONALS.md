# Discounted behavioral defects past 64 bits (doc03 ex1 rows 13, 27)

Task t-2026-12-24-mettadinc-wx-ex1-forkunion-wide. Beyond release only; release 1 answers as before.

## What the documents say
- doc03 Table tab:ex1floor and the table for the gentle decay give `MeasureBehavioral RoundedTV20 (Discount (Rat 9 10))` as 0.9^6
  (row 13) and 27/220 (row 27); see tests/dcalc/examples_e2e/doc_expected.tsv.
- The value is the largest g^k d0 over the words of length k from two states with the same code, less the code distance.

## Why the engine refused
The answers fit 64 bits. The search did not: it formed g^k for every reachable pair, and (9/10)^19 has a 64-bit denominator, one bit
more than int64 holds. Any overflow refused the request.

## Rules marked "ours"
1. **Exact at any width inside the search.** When the 64-bit search overflows, it is repeated with the arbitrary-precision rationals of
   docs/RATIONALS.md. Requests that did not overflow take the old path unchanged.
2. **Early stop.** For 0 <= g <= 1, a pair k steps away contributes at most g^k max(d0). The search from a pair stops when that is not
   above the best value found. This drops only values that cannot win.
3. **A result must fit 64 bits.** If the maximum of any pair does not, the request is Unsupported. Nothing is rounded.
   Limit: (1/2)^62 is answered, (1/2)^63 is refused.
4. The word witness compares its candidates in the same exact arithmetic.

The second, independent fixpoint computation (`dc_g_beh_ref`) stays in 64 bits and still refuses on overflow.

## Gates
`tests/dcalc/wx_ex1wide/run_ex1wide.py` computes every expected value in separate Python code: a canary at, just under and just past
the limit, long words with small maxima, and rows 13 and 27. `run_ex1wide_mutants.py` holds the mutants, among them the overflow check
removed.
