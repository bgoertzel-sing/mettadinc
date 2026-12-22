# KernelOf member tolerances and GaugeFrom (doc03 ex3, beyond release only)

Step 17 (T-EX3-GRADED). Covers the 8 ex3 rows listed in `tests/dcalc/wx_ex3graded/ex3_rows_at_start.tsv`.
Line numbers refer to the text files: S = `docs/e0/docs/01_language_specification/mettadinc_language_spec.txt`,
D3 = `docs/e0/docs/03_four_worked_examples/mettadinc_worked_examples.txt`.
W05 (`05_live_memory_part2/mettadinc_live_memory.txt`) has no lines on kernel hives, KernelOf or GaugeFrom.
A grep for "kernel hive", "KernelOf", "GaugeFrom" and "response tolerance" finds none, so this note cites S and D3.

## 1. Member tolerance and correspondence: the distance d

- S l.2851-2858 (Def 10.3): alpha_i(x, x') = 1 - sup_m d(nu_i(x, m), nu_i(x', m)), and
  c_ij(x, y) = 1 - sup_m d(nu_i(x, m), nu_j(y, iota m)). Gauge saturation: alpha^G_i(x, x') = max_{g in G_i} 1 - sup_m d(nu_i(x, m), nu_i(x', g m)).
  Each correspondence becomes alpha^G_i o c_ij o alpha^G_j.
- d is the distance between response laws. S l.2784 measures transfers on "response laws within total variation".
  The default metric of CheckTransfer is RewardLawTV (S l.4731).
- S l.2862-2865 (Prop 10.4) assumes "crisp response tolerances". S l.2896-2898: KernelOf "is supported under the
  hypotheses of Proposition 10.4 only".
- D3 l.1766-1768 and l.1940-1942: the tolerance "identifies cells with identical rows of rewards", which leaves 17
  classes per robot and 63 nodes.
- doc03's oracle (`validation_bundles/ex3_skill_share/hive.py`, `kernel_hive`) uses d = TV, which is
  `F(int(a != b))` for point rewards.

Rule. KernelOf computes every degree with d = RewardLawTV, as the documents above write it. For point-valued responses
this distance is 0 when the rewards are equal as rationals and 1 otherwise.
The engine's tr_dist(RewardLawTV) is the same distance CheckTransfer uses. It also compares non-rational rewards (by
equality), so KernelOf no longer refuses them with "member tolerances need rational responses". Every degree is an exact rational.
A degree outside {0, 1} (not reachable with point responses) answers Unsupported: "outside the hypotheses of
Proposition 10.4". It is never rounded.

Before this step the engine used the ExpectedReward distance |r - r'|. That gives degree 1/2 between rewards 1/2 and 1,
and it is why the 7 kernel rows answered "graded member tolerance". It is not doc03's reading. A copy of the oracle
patched to use |r - r'| fails 8 of its 57 checks (unsaturated cost 17/441 instead of 4/147, holonomy 28 pairs instead
of 12, FullGauge and Transported incoherent, docking cost 40/441 instead of 4/63). The unpatched oracle passes 57/57.
See `tests/dcalc/wx_ex3graded/evidence/`.

The graded hive claims (CheckKernelCoherence, Holonomy, ConsensusCost) are unchanged. They read the exact degrees
(spec Def 10.1, `docs/m6graded`). With crisp degrees they coincide with the crisp claims.

Composition in the saturated correspondence. S writes alpha o c o alpha and does not name the operator.
The oracle uses min, and the hive claims compose with max-Lukasiewicz. With 0/1 degrees the two agree.
**ours**: the engine evaluates only the crisp case, so no choice between them is made. The reason is that a graded case
is outside Prop 10.4.

## 2. GaugeFrom: a gauge transported from one member

- D3 l.1931-1936: the gauge declared at A is carried to B and C ("the up-down mirror at A and the left-right mirror at
  B and at C"). "The proposed field GaugeFrom declares the gauge at one member and lets the checker transport it
  along the edges, including this consistency check."
- D3 l.2131-2132 and l.4476-4480 (the registry entry, also in `ex3_registry_patch.json`): "(GaugeFrom member symmetry+):
  declare the gauge at one member; the checker transports it along the declared edges by conjugation with the method
  pushforwards, reports the transported gauges, and checks that the transport around each cycle returns the declared
  gauge".
- D3 l.1760-1763: along an edge i -> j, iota^-1 G_j iota = G_i on methods, and likewise on states.
- The oracle's `transport(t, g)` gives target methods p = iota o g o iota^-1.

Rule. Starting at the GaugeFrom member, each generator g is carried along each declared Edge T (Source i, Target j)
to j as follows:
- methods: iota_T o g_M o iota_T^-1;
- states: phi_T^-1 o g_S o phi_T, where phi_T: X_j -> X_i is the state pullback.

Edges are visited in declaration order, from members already reached. The transported generators are the gauge of
each member; the CheckTransferHive checks (symmetry, intertwining on every edge, holonomy in the base gauge) then run
as with declared Gauge fields. For the consistency check, transporting around each declared Cycle must return the
declared group, compared as groups.

**ours**:
- phi_T and iota_T must be bijections, otherwise Unsupported. The conjugation needs inverses.
- (GaugeFrom ..) together with a (Gauge ..) field is InvalidInput, because the two declarations would compete.
- The Checked answer reports every member's transported gauge group in an Evidence field
  `(TransportedGauges (Member (Methods (Entries ..)) ..) ..)`. Only the method parts are shown, which keeps the answer
  short; the state parts follow from phi.
- Rather than a separate "transport consistency" status, an inconsistency answers Refuted with the cycle, the
  declared group and the returned group.

## 3. Release mode

All of the above is beyond release only. In release mode KernelOf, CheckKernelCoherence on derived hives and GaugeFrom
answer exactly as at the start commit 851e7a3; the byte-diff checks this.
