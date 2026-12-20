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
| ex3 (doc03 ex3) | 0 | 0 | 0 | 8 | 8 |
| ex4 (doc03 ex4) | 0 | 0 | 0 | 0 | 0 |
| ls (doc05) | 0 | 1 | 18 | 0 | 19 |
| mg (doc04) | 0 | 0 | 0 | 45 | 45 |
| wx (doc06) | 0 | 0 | 4 | 0 | 4 |
| all | 0 | 4 | 22 | 62 | 88 |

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
| ex3 | 13 | SkillShare | `(CheckTransferHive FromBase)` | d | (GaugeFrom ..) in the transfer table engine: a gauge transported from one member | 1-2 days |
| ex3 | 14 | SkillShare | `(CheckKernelCoherence (Output Unsaturated Hive))` | d | graded member tolerances in KernelOf: the kernel engines take crisp 0/1 degrees only | 2-3 days |
| ex3 | 15 | SkillShare | `(Holonomy (Output Unsaturated Hive) (Cycle A B C))` | d | graded member tolerances in KernelOf: the kernel engines take crisp 0/1 degrees only | 2-3 days |
| ex3 | 16 | SkillShare | `(ConsensusCost (Output Unsaturated Hive))` | d | graded member tolerances in KernelOf: the kernel engines take crisp 0/1 degrees only | 2-3 days |
| ex3 | 17 | SkillShare | `(CheckKernelCoherence (Output SaturatedFull Hive))` | d | graded member tolerances in KernelOf: the kernel engines take crisp 0/1 degrees only | 2-3 days |
| ex3 | 18 | SkillShare | `(CheckKernelCoherence (Output SaturatedCopied Hive))` | d | graded member tolerances in KernelOf: the kernel engines take crisp 0/1 degrees only | 2-3 days |
| ex3 | 19 | SkillShare | `(CheckKernelCoherence (Output SaturatedTransported Hive))` | d | graded member tolerances in KernelOf: the kernel engines take crisp 0/1 degrees only | 2-3 days |
| ex3 | 28 | SkillShareDock | `(CheckKernelCoherence (Output DockSaturated Hive))` | d | graded member tolerances in KernelOf: the kernel engines take crisp 0/1 degrees only | 2-3 days |
| ls | 4 | LiveOpenItems | `(CheckNow WindowView)` | c | T-FOR-NONSYM: a For over a non-symbol carrier; approved by andy 12-19, step 15 builds it | - |
| ls | 5 | LiveOpenItems | `(CheckUpdates WindowView)` | c | T-FOR-NONSYM: a For over a non-symbol carrier; approved by andy 12-19, step 15 builds it | - |
| ls | 10 | LiveEvidence | `(CheckStatistic FirstOrMore (Method Symbolic))` | b | library BoundedSets (Decision 4: "Parallel and BoundedSets still wait") | - |
| ls | 11 | LiveGoals | `(CheckNow DaysLeft)` | c | T-FOR-NONSYM: a For over a non-symbol carrier; approved by andy 12-19, step 15 builds it | - |
| ls | 12 | LiveGoals | `(CheckNow NagForDays)` | c | T-FOR-NONSYM: a For over a non-symbol carrier; approved by andy 12-19, step 15 builds it | - |
| ls | 13 | LiveGoals | `(CheckNow BenFirst)` | c | T-FOR-NONSYM: a For over a non-symbol carrier; approved by andy 12-19, step 15 builds it | - |
| ls | 14 | LiveGoals | `(CheckNow NagForBenFirst)` | c | T-FOR-NONSYM: a For over a non-symbol carrier; approved by andy 12-19, step 15 builds it | - |
| ls | 15 | LiveGoals | `(CheckNow Cap3)` | c | T-FOR-NONSYM: a For over a non-symbol carrier; approved by andy 12-19, step 15 builds it | - |
| ls | 16 | LiveGoals | `(CheckNow NagForCap3)` | c | T-FOR-NONSYM: a For over a non-symbol carrier; approved by andy 12-19, step 15 builds it | - |
| ls | 18 | LiveGoals | `(CheckNow TwoForBoth)` | c | T-FOR-NONSYM: a For over a non-symbol carrier; approved by andy 12-19, step 15 builds it | - |
| ls | 21 | LiveArbitration | `(CheckSimulation StutterWeighted)` | c | T-FOR-NONSYM: a For over a non-symbol carrier; approved by andy 12-19, step 15 builds it | - |
| ls | 22 | LiveArbitration | `(CheckSimulation StutterNormFirst)` | c | T-FOR-NONSYM: a For over a non-symbol carrier; approved by andy 12-19, step 15 builds it | - |
| ls | 23 | LiveArbitration | `(CheckSafety NormFirst (Never (Shows unlawful True)) (Via StutterNormFirst) (Init live-start))` | c | T-FOR-NONSYM: a For over a non-symbol carrier; approved by andy 12-19, step 15 builds it | - |
| ls | 24 | LiveArbitration | `(CheckSafety Weighted (Never (Shows unlawful True)) (Via StutterWeighted) (Init live-start))` | c | T-FOR-NONSYM: a For over a non-symbol carrier; approved by andy 12-19, step 15 builds it | - |
| ls | 26 | LiveMotivation | `(CheckBlockPartition SafePlain (Of PlainWatch) (Budget (Unrollings 8)))` | c | T-FOR-NONSYM: a For over a non-symbol carrier; approved by andy 12-19, step 15 builds it | - |
| ls | 27 | LiveMotivation | `(CheckBlockPartition SafeFloor (Of FloorWatch))` | c | T-FOR-NONSYM: a For over a non-symbol carrier; approved by andy 12-19, step 15 builds it | - |
| ls | 28 | LiveMotivation | `(CheckImplementation OrderSwapGoals (Grade 1 (Rat 9 10)))` | c | T-FOR-NONSYM: a For over a non-symbol carrier; approved by andy 12-19, step 15 builds it | - |
| ls | 29 | LiveMotivation | `(CheckImplementation OrderSwapGoals (Grade 1 (Rat 4 5)))` | c | T-FOR-NONSYM: a For over a non-symbol carrier; approved by andy 12-19, step 15 builds it | - |
| ls | 30 | LiveMotivation | `(CheckImplementation OrderSwapSettled (Grade 1 0))` | c | T-FOR-NONSYM: a For over a non-symbol carrier; approved by andy 12-19, step 15 builds it | - |
| mg | 12 | ContextBlock | `(CheckNow RecencyF)` | d | Encode map block-* (ContextBlock) calls the parameterised maps block, hidden-slot, key and rank, with Switch, If, Le and And, in a Body; the M0 Body evaluator admits Tuple, Add and Mul only (model.c) | 1-2 days |
| mg | 13 | ContextBlock | `(CheckNow RecencyO)` | d | Encode map block-* (ContextBlock) calls the parameterised maps block, hidden-slot, key and rank, with Switch, If, Le and And, in a Body; the M0 Body evaluator admits Tuple, Add and Mul only (model.c) | 1-2 days |
| mg | 14 | ContextBlock | `(CheckNow RecencyA)` | d | Encode map block-* (ContextBlock) calls the parameterised maps block, hidden-slot, key and rank, with Switch, If, Le and And, in a Body; the M0 Body evaluator admits Tuple, Add and Mul only (model.c) | 1-2 days |
| mg | 15 | ContextBlock | `(CheckNow RelevanceF)` | d | Encode map block-* (ContextBlock) calls the parameterised maps block, hidden-slot, key and rank, with Switch, If, Le and And, in a Body; the M0 Body evaluator admits Tuple, Add and Mul only (model.c) | 1-2 days |
| mg | 16 | ContextBlock | `(CheckNow RelevanceO)` | d | Encode map block-* (ContextBlock) calls the parameterised maps block, hidden-slot, key and rank, with Switch, If, Le and And, in a Body; the M0 Body evaluator admits Tuple, Add and Mul only (model.c) | 1-2 days |
| mg | 17 | ContextBlock | `(CheckNow RelevanceA)` | d | Encode map block-* (ContextBlock) calls the parameterised maps block, hidden-slot, key and rank, with Switch, If, Le and And, in a Body; the M0 Body evaluator admits Tuple, Add and Mul only (model.c) | 1-2 days |
| mg | 18 | ContextBlock | `(CheckNow ProtectedF)` | d | Encode map block-* (ContextBlock) calls the parameterised maps block, hidden-slot, key and rank, with Switch, If, Le and And, in a Body; the M0 Body evaluator admits Tuple, Add and Mul only (model.c) | 1-2 days |
| mg | 19 | ContextBlock | `(CheckNow ProtectedO)` | d | Encode map block-* (ContextBlock) calls the parameterised maps block, hidden-slot, key and rank, with Switch, If, Le and And, in a Body; the M0 Body evaluator admits Tuple, Add and Mul only (model.c) | 1-2 days |
| mg | 20 | ContextBlock | `(CheckNow ProtectedA)` | d | Encode map block-* (ContextBlock) calls the parameterised maps block, hidden-slot, key and rank, with Switch, If, Le and And, in a Body; the M0 Body evaluator admits Tuple, Add and Mul only (model.c) | 1-2 days |
| mg | 21 | ContextBlock | `(CheckNow ConsumerF)` | d | Encode map block-* (ContextBlock) calls the parameterised maps block, hidden-slot, key and rank, with Switch, If, Le and And, in a Body; the M0 Body evaluator admits Tuple, Add and Mul only (model.c) | 1-2 days |
| mg | 22 | ContextBlock | `(CheckNow ConsumerO)` | d | Encode map block-* (ContextBlock) calls the parameterised maps block, hidden-slot, key and rank, with Switch, If, Le and And, in a Body; the M0 Body evaluator admits Tuple, Add and Mul only (model.c) | 1-2 days |
| mg | 23 | ContextBlock | `(CheckNow ConsumerA)` | d | Encode map block-* (ContextBlock) calls the parameterised maps block, hidden-slot, key and rank, with Switch, If, Le and And, in a Body; the M0 Body evaluator admits Tuple, Add and Mul only (model.c) | 1-2 days |
| mg | 24 | EvidenceMemory | `(Defects MajorityC)` | d | Encode map majority uses Lt in a Cases body, which the M2 lowering does not take (source reading) | 0.5-1 day |
| mg | 25 | EvidenceMemory | `(CheckBehavioral CountsC)` | d | an M2 engine for more than 256 states (the M2 tables are n x n and capped at 256; the machine has 3^6 = 729 states) | 3-5 days |
| mg | 27 | EvidenceMemory | `(CheckNow CountsE)` | d | the machine (Eff, or AllThree which observes eff) has the Observe map eff, (Min 2 (Add (seen ..) ..)): Min over map calls; the same module answers machines without eff (CountsR, DistinctR) (source reading) | 0.5-1 day |
| mg | 30 | EvidenceMemory | `(CheckBehavioral DistinctR)` | d | an M2 engine for more than 256 states (the M2 tables are n x n and capped at 256; the machine has 3^6 = 729 states) | 3-5 days |
| mg | 32 | EvidenceMemory | `(CheckBehavioral ProtectedR)` | d | an M2 engine for more than 256 states (the M2 tables are n x n and capped at 256; the machine has 3^6 = 729 states) | 3-5 days |
| mg | 34 | EvidenceMemory | `(CheckNow ProtectedE)` | d | the machine (Eff, or AllThree which observes eff) has the Observe map eff, (Min 2 (Add (seen ..) ..)): Min over map calls; the same module answers machines without eff (CountsR, DistinctR) (source reading) | 0.5-1 day |
| mg | 35 | EvidenceMemory | `(CheckUpdates ProvenanceAll)` | d | the machine (Eff, or AllThree which observes eff) has the Observe map eff, (Min 2 (Add (seen ..) ..)): Min over map calls; the same module answers machines without eff (CountsR, DistinctR) (source reading) | 0.5-1 day |
| mg | 36 | EvidenceMemory | `(CheckUpdates MinimalAll)` | d | the machine (Eff, or AllThree which observes eff) has the Observe map eff, (Min 2 (Add (seen ..) ..)): Min over map calls; the same module answers machines without eff (CountsR, DistinctR) (source reading) | 0.5-1 day |
| mg | 37 | EvidenceMemory | `(CheckBehavioral MinimalAll)` | d | the machine (Eff, or AllThree which observes eff) has the Observe map eff, (Min 2 (Add (seen ..) ..)): Min over map calls; the same module answers machines without eff (CountsR, DistinctR) (source reading) | 0.5-1 day |
| mg | 38 | EvidenceMemory | `ContraMemory` | d | an M2 engine for more than 256 states (the M2 tables are n x n and capped at 256; the machine has 3^6 = 729 states) | 3-5 days |
| mg | 39 | EvidenceMemory | `EffMemory` | d | the machine (Eff, or AllThree which observes eff) has the Observe map eff, (Min 2 (Add (seen ..) ..)): Min over map calls; the same module answers machines without eff (CountsR, DistinctR) (source reading) | 0.5-1 day |
| mg | 40 | EvidenceMemory | `RegenMemory` | d | an M2 engine for more than 256 states (the M2 tables are n x n and capped at 256; the machine has 3^6 = 729 states) | 3-5 days |
| mg | 41 | EvidenceMemory | `AnchorMemory` | d | an M2 engine for more than 256 states (the M2 tables are n x n and capped at 256; the machine has 3^6 = 729 states) | 3-5 days |
| mg | 42 | EvidenceMemory | `FullMemory` | d | the machine (Eff, or AllThree which observes eff) has the Observe map eff, (Min 2 (Add (seen ..) ..)): Min over map calls; the same module answers machines without eff (CountsR, DistinctR) (source reading) | 0.5-1 day |
| mg | 57 | ItemGoals | `(CheckNow NagForDays)` | d | lowering: Encode map nag targets Bool; a (To Bool) map is lowered only as an Observe port | 0.5-1 day |
| mg | 58 | ItemGoals | `(CheckNow BenFirst)` | d | lowering: Map nag-ben-first: Body uses And, an operator outside the M0 fragment, which admits Tuple, Add and Mul in map bodies | 0.5-1 day |
| mg | 59 | ItemGoals | `(CheckNow NagForBenFirst)` | d | lowering: Machine BenFirstGoal: Map nag-ben-first: Body uses And, an operator outside the M0 fragment, which admits Tuple, Add and Mul in map bodies | 0.5-1 day |
| mg | 60 | ItemGoals | `(CheckNow Cap3)` | d | Encode map nag-cap3 targets Bool; a (To Bool) map is lowered only as an Observe (as mg 57 and 61 say) | 0.5 day |
| mg | 61 | ItemGoals | `(CheckNow NagForCap3)` | d | lowering: Encode map nag targets Bool; a (To Bool) map is lowered only as an Observe port | 0.5-1 day |
| mg | 63 | ItemGoals | `BenFirstMemory` | d | Machine BenFirstGoal: Map nag-ben-first: Body uses And (as mg 58 and 59 say); the M0 Body evaluator admits Tuple, Add and Mul only (model.c) | 0.5-1 day |
| mg | 67 | ItemGoals | `(CheckNow AntiAsNag)` | d | Encode map anti-nag targets Bool and its Body uses Not (as mg 68 says) | 0.5-1 day |
| mg | 68 | ItemGoals | `(CheckNow NagForAntiNag)` | d | lowering: Machine AntiNagGoal: Observe anti: Map anti-nag: Body uses Not, an operator outside the M0 fragment, which admits Tuple, Add and Mul in map bodies | 0.5-1 day |
| mg | 69 | ItemGoals | `AntiNagMemory` | d | Machine AntiNagGoal: Observe anti: Map anti-nag: Body uses Not (as mg 68 says); the M0 Body evaluator admits Tuple, Add and Mul only (model.c) | 0.5-1 day |
| mg | 71 | ItemGoals | `(CheckInterpretation NagFollowUps BenFirstFollowUps)` | d | lowering: Map nag-ben-first: Body uses And, an operator outside the M0 fragment, which admits Tuple, Add and Mul in map bodies | 0.5-1 day |
| mg | 74 | ItemGoals | `(CheckInterpretation NagFollowUps AntiNagFollowUps)` | d | lowering: Observe anti: Map anti-nag: Body uses Not, an operator outside the M0 fragment, which admits Tuple, Add and Mul in map bodies | 0.5-1 day |
| mg | 75 | ItemGoals | `(CheckInterpretation NagFollowUps AntiNagWaits)` | d | lowering: Observe anti: Map anti-nag: Body uses Not, an operator outside the M0 fragment, which admits Tuple, Add and Mul in map bodies | 0.5-1 day |
| mg | 83 | MotivationGrid | `(CheckImplementation OrderSwapFloor (Grade 1 (Rat 1 2)))` | d | CheckImplementation restricted by (Pairs same-stimulus): the engine checks every pair, not a predicate-restricted set | 1 day |
| mg | 84 | MotivationGrid | `(CheckImplementation OrderSwapDamped (Grade 1 (Rat 1 2)))` | d | CheckImplementation restricted by (Pairs same-stimulus): the engine checks every pair, not a predicate-restricted set | 1 day |
| mg | 85 | MotivationGrid | `(CheckImplementation OrderSwapSettled (Grade 1 (Rat 1 2)))` | d | CheckImplementation restricted by (Pairs same-stimulus): the engine checks every pair, not a predicate-restricted set | 1 day |
| mg | 86 | MotivationGrid | `(CheckImplementation OrderSwapSettled (Grade 1 (Rat 1 4)))` | d | CheckImplementation restricted by (Pairs same-stimulus): the engine checks every pair, not a predicate-restricted set | 1 day |
| mg | 87 | MotivationGrid | `(CheckImplementation NearBoundaryFloor (Grade (Rat 1 2) (Rat 3 4)))` | d | CheckImplementation restricted by (Pairs near-boundary): the engine checks every pair, not a predicate-restricted set | 1 day |
| mg | 88 | MotivationGrid | `(CheckImplementation NearBoundaryFloor (Grade (Rat 1 2) (Rat 1 2)))` | d | CheckImplementation restricted by (Pairs near-boundary): the engine checks every pair, not a predicate-restricted set | 1 day |
| mg | 89 | MotivationGrid | `(CheckImplementation NearBoundaryDamped (Grade (Rat 1 2) (Rat 5 8)))` | d | CheckImplementation restricted by (Pairs near-boundary): the engine checks every pair, not a predicate-restricted set | 1 day |
| wx | 4 | WMTMStore | `(CheckNow WindowView)` | c | T-FOR-NONSYM: a For over a non-symbol carrier; approved by andy 12-19, step 15 builds it | - |
| wx | 5 | WMTMStore | `(CheckUpdates WindowView)` | c | T-FOR-NONSYM: a For over a non-symbol carrier; approved by andy 12-19, step 15 builds it | - |
| wx | 10 | WMTMRelease | `(CheckNow CarriedIndex)` | c | T-FOR-NONSYM: a For over a non-symbol carrier; approved by andy 12-19, step 15 builds it | - |
| wx | 14 | WMTMRelease | `(CheckNow TwoForThree)` | c | T-FOR-NONSYM: a For over a non-symbol carrier; approved by andy 12-19, step 15 builds it | - |
