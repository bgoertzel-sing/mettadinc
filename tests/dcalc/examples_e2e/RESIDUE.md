# Rows still Unsupported at head (beyond release)

Written by `tests/dcalc/wx_residue/make_residue.py` from `out/*_beyond.tsv` (worked examples step 14, T-RESIDUE).
One line per Unsupported row, with exactly one reason class:
(a) needs an artifact Ben said does not exist; (b) a library andy deferred (Parallel, BoundedSets);
(c) approved by andy 12-19, step 15 builds it (T-FOR-NONSYM); (d) other, with the missing piece and an estimate.
Class (d) pieces come from the refusal text. Where the refusal names only the declaration, the piece comes from the module source, and the line says "source reading".

## Counts

| document | a | b | c | d | total |
|---|---|---|---|---|---|
| ex1 (doc03 ex1) | 0 | 3 | 0 | 9 | 12 |
| ex2 (doc03 ex2) | 0 | 0 | 0 | 0 | 0 |
| ex3 (doc03 ex3) | 0 | 0 | 0 | 0 | 0 |
| ex4 (doc03 ex4) | 0 | 0 | 0 | 0 | 0 |
| ls (doc05) | 0 | 1 | 0 | 9 | 10 |
| mg (doc04) | 0 | 0 | 0 | 17 | 17 |
| wx (doc06) | 0 | 0 | 0 | 0 | 0 |
| all | 0 | 4 | 0 | 35 | 39 |

## Rows

| doc | row | module | request | class | reason or missing piece | estimate |
|---|---|---|---|---|---|---|
| ex1 | 13 | BeliefMemory | `(MeasureBehavioral RoundedTV20 (Discount (Rat 9 10)))` | d | exact rationals wider than 64 bits in the graded engine (DcRat is int64/int64) | 1-2 days |
| ex1 | 27 | GentleMemory | `(MeasureBehavioral RoundedTV20 (Discount (Rat 9 10)))` | d | exact rationals wider than 64 bits in the graded engine (DcRat is int64/int64) | 1-2 days |
| ex1 | 37 | GentleMemory | `WeakestGreedy` | d | the Greedy search in WeakestWithin (only Exhaustive is built, ops_weakest.c) | 1 day |
| ex1 | 43 | GentleMemory | `FewestCenters` | d | the Radius defect kind in WeakestWithin (not lowered to the M2 engine) | 1-2 days |
| ex1 | 44 | GentleMemory | `ColdStoreCenters` | d | built on Derive FewestCenters, which is itself Unsupported (see its row); no further piece once that row is built | - |
| ex1 | 45 | AgentMemory | `(CheckBehavioral Grid6 (Within (Rat 1 5)))` | b | library Parallel (Decision 4: "Parallel and BoundedSets still wait") | - |
| ex1 | 46 | AgentMemory | `(CheckBehavioral Fewest6 (Within (Rat 1 5)))` | b | library Parallel (Decision 4: "Parallel and BoundedSets still wait") | - |
| ex1 | 47 | AgentMemory | `(MeasureBehavioral Grid6 (Discount (Rat 9 10)))` | b | library Parallel (Decision 4: "Parallel and BoundedSets still wait") | - |
| ex1 | 50 | ReceiptLedger | `(MeasureBehavioral Counts)` | d | behavioral (word) defects on a machine with Merge ports: the M2 words are Action words; the documents give no word semantics for Merge | 1-2 days once the semantics is written |
| ex1 | 54 | ReceiptLedger | `(CheckImplementation ThreeWay (Grade 1 0))` | d | a fork-union Map as Ideal/Actual in CheckImplementation (the implementation engine takes single-state maps) | 1-2 days |
| ex1 | 55 | ReceiptLedger | `(CheckImplementation ThreeWayClean (Grade 1 0))` | d | a fork-union Map as Ideal/Actual in CheckImplementation (the implementation engine takes single-state maps) | 1-2 days |
| ex1 | 57 | ReceiptLedger | `(CheckBehavioral Compacted (Within (Rat 1 10)))` | d | behavioral (word) defects on a machine with Merge ports: the M2 words are Action words; the documents give no word semantics for Merge | 1-2 days once the semantics is written |
| ls | 10 | LiveEvidence | `(CheckStatistic FirstOrMore (Method Symbolic))` | b | library BoundedSets (Decision 4: "Parallel and BoundedSets still wait") | - |
| ls | 21 | LiveArbitration | `(CheckSimulation StutterWeighted)` | d | symbolic CheckSimulation over a For family on a real carrier: (Matching Stutter) simulation obligations, two of them nonlinear (the evidence update multiplies the state c by the parameter lambda, W05 l.1733-1735), which dcalc-lra (linear) cannot decide; CheckSafety transfers along that simulation | 3-5 days (needs a nonlinear procedure) |
| ls | 22 | LiveArbitration | `(CheckSimulation StutterNormFirst)` | d | symbolic CheckSimulation over a For family on a real carrier: (Matching Stutter) simulation obligations, two of them nonlinear (the evidence update multiplies the state c by the parameter lambda, W05 l.1733-1735), which dcalc-lra (linear) cannot decide; CheckSafety transfers along that simulation | 3-5 days (needs a nonlinear procedure) |
| ls | 23 | LiveArbitration | `(CheckSafety NormFirst (Never (Shows unlawful True)) (Via StutterNormFirst) (Init live-start))` | d | symbolic CheckSafety over a For family on a real carrier: (Matching Stutter) simulation obligations, two of them nonlinear (the evidence update multiplies the state c by the parameter lambda, W05 l.1733-1735), which dcalc-lra (linear) cannot decide; CheckSafety transfers along that simulation | 3-5 days (needs a nonlinear procedure) |
| ls | 24 | LiveArbitration | `(CheckSafety Weighted (Never (Shows unlawful True)) (Via StutterWeighted) (Init live-start))` | d | symbolic CheckSafety over a For family on a real carrier: (Matching Stutter) simulation obligations, two of them nonlinear (the evidence update multiplies the state c by the parameter lambda, W05 l.1733-1735), which dcalc-lra (linear) cannot decide; CheckSafety transfers along that simulation | 3-5 days (needs a nonlinear procedure) |
| ls | 26 | LiveMotivation | `(CheckBlockPartition SafePlain (Of PlainWatch) (Budget (Unrollings 8)))` | d | symbolic CheckBlockPartition on real states: the inductive-invariant check (W05 l.1869-1879) and, for Refuted, a bounded search for a reachable run | 2-3 days |
| ls | 27 | LiveMotivation | `(CheckBlockPartition SafeFloor (Of FloorWatch))` | d | symbolic CheckBlockPartition on real states: the inductive-invariant check (W05 l.1869-1879) and, for Refuted, a bounded search for a reachable run | 2-3 days |
| ls | 28 | LiveMotivation | `(CheckImplementation OrderSwapGoals (Grade 1 (Rat 9 10)))` | d | symbolic CheckImplementation with (Grade 1 r): the supremum over real states of the goal-weight distance under (OneMinusAbsoluteDifference) pullbacks (W05 l.1880-1887) | 2-3 days |
| ls | 29 | LiveMotivation | `(CheckImplementation OrderSwapGoals (Grade 1 (Rat 4 5)))` | d | symbolic CheckImplementation with (Grade 1 r): the supremum over real states of the goal-weight distance under (OneMinusAbsoluteDifference) pullbacks (W05 l.1880-1887) | 2-3 days |
| ls | 30 | LiveMotivation | `(CheckImplementation OrderSwapSettled (Grade 1 0))` | d | symbolic CheckImplementation with (Grade 1 r): the supremum over real states of the goal-weight distance under (OneMinusAbsoluteDifference) pullbacks (W05 l.1880-1887) | 2-3 days |
| mg | 24 | EvidenceMemory | `(Defects MajorityC)` | d | an M2 engine for more than 256 states (the M2 tables are n x n and capped at 256; the machine has 3^6 = 729 states) | 3-5 days |
| mg | 25 | EvidenceMemory | `(CheckBehavioral CountsC)` | d | an M2 engine for more than 256 states (the M2 tables are n x n and capped at 256; the machine has 3^6 = 729 states) | 3-5 days |
| mg | 30 | EvidenceMemory | `(CheckBehavioral DistinctR)` | d | an M2 engine for more than 256 states (the M2 tables are n x n and capped at 256; the machine has 3^6 = 729 states) | 3-5 days |
| mg | 32 | EvidenceMemory | `(CheckBehavioral ProtectedR)` | d | an M2 engine for more than 256 states (the M2 tables are n x n and capped at 256; the machine has 3^6 = 729 states) | 3-5 days |
| mg | 37 | EvidenceMemory | `(CheckBehavioral MinimalAll)` | d | an M2 engine for more than 256 states (the M2 tables are n x n and capped at 256; the machine has 3^6 = 729 states) | 3-5 days |
| mg | 38 | EvidenceMemory | `ContraMemory` | d | an M2 engine for more than 256 states (the M2 tables are n x n and capped at 256; the machine has 3^6 = 729 states) | 3-5 days |
| mg | 39 | EvidenceMemory | `EffMemory` | d | an M2 engine for more than 256 states (the M2 tables are n x n and capped at 256; the machine has 3^6 = 729 states) | 3-5 days |
| mg | 40 | EvidenceMemory | `RegenMemory` | d | an M2 engine for more than 256 states (the M2 tables are n x n and capped at 256; the machine has 3^6 = 729 states) | 3-5 days |
| mg | 41 | EvidenceMemory | `AnchorMemory` | d | an M2 engine for more than 256 states (the M2 tables are n x n and capped at 256; the machine has 3^6 = 729 states) | 3-5 days |
| mg | 42 | EvidenceMemory | `FullMemory` | d | an M2 engine for more than 256 states (the M2 tables are n x n and capped at 256; the machine has 3^6 = 729 states) | 3-5 days |
| mg | 83 | MotivationGrid | `(CheckImplementation OrderSwapFloor (Grade 1 (Rat 1 2)))` | d | CheckImplementation restricted by (Pairs same-stimulus): the engine checks every pair, not a predicate-restricted set | 1 day |
| mg | 84 | MotivationGrid | `(CheckImplementation OrderSwapDamped (Grade 1 (Rat 1 2)))` | d | CheckImplementation restricted by (Pairs same-stimulus): the engine checks every pair, not a predicate-restricted set | 1 day |
| mg | 85 | MotivationGrid | `(CheckImplementation OrderSwapSettled (Grade 1 (Rat 1 2)))` | d | CheckImplementation restricted by (Pairs same-stimulus): the engine checks every pair, not a predicate-restricted set | 1 day |
| mg | 86 | MotivationGrid | `(CheckImplementation OrderSwapSettled (Grade 1 (Rat 1 4)))` | d | CheckImplementation restricted by (Pairs same-stimulus): the engine checks every pair, not a predicate-restricted set | 1 day |
| mg | 87 | MotivationGrid | `(CheckImplementation NearBoundaryFloor (Grade (Rat 1 2) (Rat 3 4)))` | d | CheckImplementation restricted by (Pairs near-boundary): the engine checks every pair, not a predicate-restricted set | 1 day |
| mg | 88 | MotivationGrid | `(CheckImplementation NearBoundaryFloor (Grade (Rat 1 2) (Rat 1 2)))` | d | CheckImplementation restricted by (Pairs near-boundary): the engine checks every pair, not a predicate-restricted set | 1 day |
| mg | 89 | MotivationGrid | `(CheckImplementation NearBoundaryDamped (Grade (Rat 1 2) (Rat 5 8)))` | d | CheckImplementation restricted by (Pairs near-boundary): the engine checks every pair, not a predicate-restricted set | 1 day |
