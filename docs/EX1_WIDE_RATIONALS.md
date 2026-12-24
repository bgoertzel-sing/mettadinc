# Discounted behavioral defects past 64 bits (doc03 ex1 rows 13, 27)

Task t-2026-12-24-mettadinc-wx-ex1-forkunion-wide. Beyond release only; release 1 answers as before.

## What the documents say
- doc03 gives `MeasureBehavioral RoundedTV20 (Discount (Rat 9 10))` as 0.9^6 for the floor-halving decay (row 13,
  mettadinc_worked_examples.tex l.710) and as 27/220 for the gentle decay (row 27, l.778).
- doc_expected.tsv had row 13 as "0.96": the .txt extract of the document (l.753) lost the superscript. Corrected in this task from
  the .tex; ex1_oracle.py l.183 and ex1_results.json l.426 in Ben's bundle also give 531441/1000000.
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
   Reason: results are stored and printed as 64-bit rationals, and a rounded value would be a wrong answer.
   Limit: (1/2)^62 is answered, (1/2)^63 is refused.
4. The word witness compares its candidates in the same exact arithmetic. Reason: otherwise the witness could disagree with the maximum it is given for.

The second, independent fixpoint computation (`dc_g_beh_ref`) stays in 64 bits and still refuses on overflow.

## Gates
`tests/dcalc/wx_ex1wide/run_ex1wide.py` computes every expected value in separate Python code: a canary at, just under and just past
the limit, long words with small maxima, and rows 13 and 27. `run_ex1wide_mutants.py` holds the mutants, among them the overflow check
removed.
