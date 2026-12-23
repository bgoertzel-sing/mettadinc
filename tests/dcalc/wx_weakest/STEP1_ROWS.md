# Step 1: ex1 rows whose first refusal at base names Greedy or Radius (T-EX1-WEAKEST)

Base d4e379e binary (sha256 501a4ef1a81278643235f661f364b10773405df7fe1829522c40667fc2f81e7c),
`--beyond-release` on validation_bundles/ex1_belief_memory/belief_memory.metta, the run logged in
logs/timing_ex1_beyond.log (61 result rows, 12 Unsupported). Every Unsupported row with its first
reason:

| Row | Request | First reason at base | Greedy/Radius? |
|---|---|---|---|
| 13 | BeliefMemory (MeasureBehavioral RoundedTV20 ...) | MeasureBehavioral: a rational left the 64-bit exact range | no |
| 27 | GentleMemory (MeasureBehavioral RoundedTV20 ...) | MeasureBehavioral: a rational left the 64-bit exact range | no |
| 37 | GentleMemory WeakestGreedy | WeakestWithin: search Greedy is outside the M2 fragment | **yes** (Greedy) |
| 43 | GentleMemory FewestCenters | WeakestWithin: defect kind Radius is outside the M2 fragment | **yes** (Radius) |
| 44 | GentleMemory ColdStoreCenters | InduceApprox: premise Derive FewestCenters is outside the M2 fragment | **yes** (via row 43) |
| 45 | AgentMemory (CheckBehavioral Grid6 ...) | library Parallel is outside the first release | no |
| 46 | AgentMemory (CheckBehavioral Fewest6 ...) | library Parallel is outside the first release | no |
| 47 | AgentMemory (MeasureBehavioral Grid6 ...) | library Parallel is outside the first release | no |
| 50 | ReceiptLedger (MeasureBehavioral Counts) | behavioral claims on a machine with Merge ports are outside the M2 fragment | no |
| 54 | ReceiptLedger (CheckImplementation ThreeWay ...) | Ideal/Actual Map fork-union ... outside the M2 fragment | no |
| 55 | ReceiptLedger (CheckImplementation ThreeWayClean ...) | Ideal/Actual Map fork-union ... outside the M2 fragment | no |
| 57 | ReceiptLedger (CheckBehavioral Compacted ...) | behavioral claims on a machine with Merge ports are outside the M2 fragment | no |

Confirmed: the rows in scope are exactly 37, 43 and 44 (44 is refused only because its premise is
row 43). After f0dab12 all three are Checked and the other nine refusals are unchanged
(before_after_e2e.txt).
