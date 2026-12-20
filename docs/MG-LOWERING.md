# T-MG-LOWERING: the 25 doc04 rows beyond release (t-2026-12-20-mettadinc-wx-mg-lowering)

MeTTaDinC step 16. Base: main 68c5a15, which contains c189a58 (PR #87, WX-RESIDUE) and so is not stacked.
Scope: `dcalc --beyond-release` only. With the flag off (release 1) every answer must be byte-identical.
The "after" columns in the tables below come from a prototype run on 2026-12-20 and are confirmed again by the
gates in step 4. W04 = docs/e0/docs/04_omega_memory_goals_part1/mettadinc_omega_memory_goals.txt (line).
`ours` marks a choice made in this lowering that the document does not state.

## Rows and first causes at 68c5a15 (beyond)

Step 1 (tests/dcalc/mg_lowering/step1_rows.tsv) has the reported reasons. The table below gives the real first
cause, found by tracing every skipped declaration.

| rows | module | first cause at base | doc source |
|---|---|---|---|
| mg 12-23 | ContextBlock | block-recency/-relevance/-protected/-consumer: Body uses And; under them, the To Nat maps (fam-inst-k, *-rank) name no declared carrier | W04 l.990-1049 |
| mg 24 | EvidenceMemory | Encode map majority is (To Symbol), which is no declared carrier | W04 l.1228-1231, 1261 |
| mg 57, 60, 61, 67 | ItemGoals | the Encode maps nag, nag-cap3 and anti-nag are (To Bool), lowered only as an Observe port | W04 l.1617, 1652-1653 |
| mg 58, 59, 63, 71 | ItemGoals | Map nag-ben-first: Body uses And | W04 l.1615-1616, 1620, 1629 |
| mg 68, 69, 74, 75 | ItemGoals | Map anti-nag: Body uses Not | W04 l.1652-1656 |

## Lowering (three rules, all gated by `mg_beyond(m)` = Crisp profile and `--beyond-release`)

L1, crisp logic in Body maps (`ours`). A Crisp Body map is checked and evaluated with the Cases-body logic,
which is If/Eq/And/Or/Not, plus Le/Lt through NatArith when the module uses it. Spec 5.4 reads (Body ($v) e)
as the one-case map (Cases ($v e)), so a Body map gets the operators a Cases body already has. Before this,
only Families instances (fam-inst-*) and Graded beyond-release maps had this. Evaluation is the existing
eval_body, unchanged; tabulation does logic_on for these maps.

L2, Bool Encode maps (`ours`). A (To Bool) map is accepted as the Encode map of a Representation, on the
implicit Bool carrier. WX-GRADED already did this for Graded beyond release; the gate now holds for Crisp
beyond release too. The map is tabulated on the machine's states, and its values must be True or False.

L3, base-type To (`ours`). A map whose To is Nat, Int or Symbol, with no declared carrier of that name,
takes the type-form path (spec 5.1 type-form To). It is tabulated where it is used, and its values are
collected in the image carrier named by the type. A call's result is checked against the type itself, not
the (growing) image carrier, so a value seen for the first time is admitted. Parameterised maps such as
latest, block, rank, key and hidden-slot (W04 l.999-1037) are unchanged: the Families elaborator already
instantiates them into fam-inst-*/fam-call-* maps. L1+L3 are what make those instances admissible.

## Outcome (prototype, full memory_goals.metta, 92 rows)

| rows | before | after | doc04 |
|---|---|---|---|
| mg 12-23 | Unsupported | as doc04 (Table 4) | Table 4 |
| mg 57-61, 67, 68, 71, 74, 75 | Unsupported | as doc04 | Tables 6/7 |
| mg 63 BenFirstMemory | Unsupported | Checked, 7 classes | 7 classes (Table 6) |
| mg 69 AntiNagMemory | Unsupported | Checked, 4 classes | 4 classes (Table 6) |
| mg 24 MajorityC (Defects) | Unsupported (Encode) | Unsupported: more than 256 states is outside the M2 table engine | Refuted |

mg 24 now passes the Encode gate and stops at the M2 state cap: EvidenceMemory has 3^6 = 729 states, which
is the same cause as mg 41/42 and is out of scope (step 15 RESIDUE: an M2 engine beyond 256 states).
It stays in RESIDUE.md with this new reason.

Rows outside the 25 that L3 also moves (disclosed; each has its own gate line in run_mg_lowering.py). L3 admits
EvidenceMemory's Observe map eff, (To Nat) (W04 l.1207), so:

| row | request | before | after | doc04 |
|---|---|---|---|---|
| mg 27 | (CheckNow CountsE) | Unsupported | Refuted | Refuted |
| mg 34 | (CheckNow ProtectedE) | Unsupported | Refuted | Refuted |
| mg 35 | (CheckUpdates ProvenanceAll) | Unsupported | Checked | Checked |
| mg 36 | (CheckUpdates MinimalAll) | Unsupported | Checked | Checked |
| mg 37, 39, 42 | (CheckBehavioral MinimalAll), EffMemory, FullMemory | Unsupported (eff refused) | Unsupported: more than 256 states | Table 5 |

No other mg row changes status or reason, and in release mode no mg row changes at all (gate lines "Docs mg ...").

## Release mode

Every rule tests dc_eval_beyond_release(), so release-1 lowering is unchanged. Step 5 byte-diffs every .metta
in both modes.

## Older runners re-pinned (step 5e, disclosure)

Five older runners were run against the after binary (bins/dcalc_after2, sha256 83b0701d...). Eight beyond-mode pins failed
because they pinned refusals of forms this order now lowers. Each runner passed unchanged against the before binary
(bins/dcalc_before, sha256 5cd574af...). Only the --beyond-release expectations changed; release pins are untouched.

| runner | row | old pin (beyond) | new pin (beyond) | lowering |
|---|---|---|---|---|
| m0_gap_g | NE1 | Unsupported (To Bool Encode) | Checked | L2 Bool Encode |
| m0_gap_g | NU1 | Unsupported (Eq in Body) | Checked | L1 Body logic |
| m0_body_maps | BU1 | Unsupported (If Body) | Checked | L1 |
| m0_body_maps | BU2 | Unsupported (GetTuple Body) | Checked | L1 |
| m0_bool_observe | BU1 | Unsupported (Encode into Bool) | Checked | L2 |
| wx_checkinterp | Gates Shows/NotShows | Unsupported (Not Body) | Checked (ours) | L1 |
| wx_checkinterp | Mg row 71 | Unsupported | Checked (ours) | L1 |
| wx_checkinterp | Mg row 74 | Unsupported | Refuted at (Tuple open 0 ben normal) (ours) | L1 |
| wx_checkinterp | Mg row 75 | Unsupported | Checked (ours) | L1 |

m0_body_maps BU3 (Sub) still answers Unsupported in both modes. wx_checkinterp's Nosym gate needs `nm` on PATH; this run
environment has none on the default PATH, so I ran with PATH=/hive/protomega/work/cetta-toolchain/env/bin:$PATH (gcc-nm).
That is an environment fix, not a code change. Results with the after binary: m0_gap_g, m0_body_maps, m0_bool_observe,
wx_checkinterp, wx_graded all PASS (0 failing). Logs: tests/dcalc/mg_lowering/older_runners_after.log.

## Byte-diff: rows whose output changed but whose status did not (step 5, disclosure)

bytediff2 (bins/dcalc_before vs bins/dcalc_after2, which is built from the source at HEAD eff1967) covers 367 files x 2 modes: 724 identical, 10 differing, 0 timeouts. Every difference is in beyond mode. 21 rows changed output but kept their status (the `line` column in tests/dcalc/mg_lowering/bytediff_metta.tsv numbers dcalc output result lines, not source lines), all in memory_goals.metta in the doc04, doc05 and doc06 bundles (identical copies):

| output line (bytediff_metta.tsv `line`) | status (both) | what changed | why |
|---|---|---|---|
| 24, 37, 39, 42 | Unsupported | Reason: "... is outside the M2 fragment" -> "more than 256 states is outside the M2 table engine" | lowered now; refused later at the M2 256-state cap (step 15 RESIDUE) |
| 78 (LawfulWeighted), 80 (Agreement) | Refuted | first Coverage witness: (Tuple high False False calm) -> (Tuple low False False deadline) | different enumeration order. Hand-checked against L600-666: both states are reachable from start (by the evidence or deadline action). Both have throughput=consolidate with k=False, so forbidden and conflict both hold. Both witnesses are valid. |
| 79 (LawfulNormFirst) | Checked | ObligationDigest 5e20eb58... -> 53e20dcf... only | the obligation now holds the lowered forms; Blocks, SuccessorMap and Replayed True are byte-identical |
