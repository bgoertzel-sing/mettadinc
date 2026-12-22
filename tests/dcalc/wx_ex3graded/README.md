# wx_ex3graded (t-2026-12-20-mettadinc-wx-ex3-graded, worked examples step 17)

This folder covers the KernelOf member tolerances and GaugeFrom in the transfer table engine. Both are built beyond release only.
See docs/EX3_GRADED_KERNEL.md.

## Files

- `ex3_rows_at_start.tsv` (step 1): the 8 doc03 ex3 rows whose first refusal at the start commit 851e7a3 (beyond) was the
  graded member tolerance (rows 14-19, 28) or GaugeFrom (row 13).
- `evidence/`: doc03's ex3 oracle (`validation_bundles/ex3_skill_share`, by Ben Goertzel), run unchanged (`oracle_tv.log`,
  57/57) and with the member tolerance and correspondence switched to |r - r'| (`oracle_expectedreward.patch`,
  `oracle_expectedreward.log`, 8 checks fail). This shows that doc03's numbers need the RewardLawTV distance.
- `fixtures/kg_canary.metta`: the hand-built known-answer hives.
- `run_ex3graded.py`: the gates:
  - canary in both modes;
  - doc03 ex3 rows 13-19 and 28 against the document;
  - every other ex3 row against the committed tables;
  - names.
- `run_ex3graded_mutants.py`: a control and 8 mutants. Each mutant must fail named gate lines.
- `bytediff.py` and `before_after.py`: copied unchanged from wx_fornonsym.
- `accounting.tsv`, `before_after_e2e.txt`, `bytediff_metta.tsv`, `runall_summary.txt`, `logs/`: the step 5 outputs.

## Known answers of the canary, worked by hand

Each state has one row of rewards over the methods (p, q). The three row types are P = (1, 0), H = (1/2, 1/2) and
Q = (0, 1).

| Member | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| A, C | P | H | Q | P | Q |
| B | H | P | Q | P | Q |

Under RewardLawTV, two states are related exactly when their rows are equal.

Transfers:
- AB and BC have pullback sw01 (0 <-> 1) and the identity on methods. Both are exact.
- CAs is the identity.
- CAt has pullback g = (0 2)(3 4) and pushforward p <-> q. It is exact because g with the method swap is a response
  symmetry of A.

Results:
- **Straight** (AB, BC, CAs): every correspondence keeps the row type, so the kernel is an equivalence. Coherent, cost 0.
- **Twisted** (AB, BC, CAt): CAt relates C's P states to A's Q states and C's Q states to A's P states, so the closure
  merges P and Q.
  - Ordered related pairs before the closure: within the members 3 x (2^2 + 1 + 2^2) = 27; along each of the 3 edges,
    in both directions, 2 x 9 = 18, which makes 54; 81 in all.
  - After the closure: the P/Q class has 12 nodes (144 pairs) and the H class 3 nodes (9 pairs), so 153.
  - 72 pairs are added. Each node weighs 1/15, so the cost is 72/225 = 8/25.
  - The holonomy on A relates x to z exactly when z's type is x's type with P and Q swapped.
  - CheckTransferHive Twisted is Refuted, because the holonomy is g and the gauge is trivial.
- **TwistedG** (gauges G-A, G-B = (1 2)(3 4) with the swap, G-C): the gauges intertwine on every edge and the holonomy g
  lies in G-A. The hive is Checked and its saturated kernel is coherent.
- **TwistedFrom** (GaugeFrom B G-B):
  - The gauge moves backwards along AB to A as sw01 G-B sw01 = G-A, and forwards along BC to C as G-C. The method part
    is {id, swap} at every member.
  - Around the cycle, G-A is conjugated by the holonomy g, which commutes with it, so the declared group comes back.
  - Checked, and its saturated kernel is coherent.
- **TwistedBad** (GaugeFrom A T-A, T-A = (0 3) with the identity on methods): conjugation by the holonomy g turns
  (0 3) into (2 4), so the transport around the cycle does not return the declared group. Refuted (GaugeTransport), and
  its KernelOf is Unsupported.
- **KgNear**: the rewards 1/3 and 333333/1000000 differ by 1/3000000. Exactly they are different, so the 10
  upper-triangle entries hold 6 related ones (2 per member and 2 across). A float comparison within 1e-6 would relate
  all 10.
