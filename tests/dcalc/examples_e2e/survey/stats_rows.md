# T-STATS (step 13): rows whose first refusal is C-LIB-STATISTICS or C-STAT-NOIMPL

Step 1, at start commit 241d7be, beyond mode. Source: the committed e2e tables tests/dcalc/examples_e2e/out/*_beyond.tsv
(all 7 documents), searched for the reason "library Statistics is outside the first release" (C-LIB-STATISTICS) and for any
CheckStatistic handler refusal (C-STAT-NOIMPL). No row reaches C-STAT-NOIMPL first: the library refusal comes before it.

| doc | row | module | request | first refusal (beyond) | release | document answer | source |
|---|---|---|---|---|---|---|---|
| ls | 1 | LiveOpenItems | `(CheckStatistic EventStat (Method Symbolic))` | library Statistics is outside the first release | library RationalArith is outside the first release | Conditional | doc05 Table 5 |
| ls | 2 | LiveOpenItems | `(CheckStatistic JointStat (Method Symbolic))` | library Statistics is outside the first release | library RationalArith is outside the first release | Conditional | doc05 Table 5 |
| ls | 3 | LiveOpenItems | `(CheckStatistic EngineStat (Method Symbolic))` | library Statistics is outside the first release | library RationalArith is outside the first release | Conditional | doc05 Table 5 |
| ls | 4 | LiveOpenItems | `(CheckNow WindowView)` | library Statistics is outside the first release | library RationalArith is outside the first release | Refuted | doc05 Table 5 |
| ls | 5 | LiveOpenItems | `(CheckUpdates WindowView)` | library Statistics is outside the first release | library RationalArith is outside the first release | Refuted | doc05 Table 5 |
| ls | 6 | LiveOpenItems | `(CheckStatistic EventIndex (Method Lift))` | library Statistics is outside the first release | library RationalArith is outside the first release | Conditional | doc05 Table 5 |
| ls | 7 | LiveOpenItems | `(CheckStatistic JointIndex (Method Lift))` | library Statistics is outside the first release | library RationalArith is outside the first release | Conditional | doc05 Table 5 |
| ls | 8 | LiveOpenItems | `(CheckStatistic EngineIndex (Method Lift))` | library Statistics is outside the first release | library RationalArith is outside the first release | Conditional | doc05 Table 5 |
| ls | 11 | LiveGoals | `(CheckNow DaysLeft)` | library Statistics is outside the first release | library RationalArith is outside the first release | Conditional | doc05 Table 7 |
| ls | 12 | LiveGoals | `(CheckNow NagForDays)` | library Statistics is outside the first release | library RationalArith is outside the first release | Refuted | doc05 Table 7 |
| ls | 13 | LiveGoals | `(CheckNow BenFirst)` | library Statistics is outside the first release | library RationalArith is outside the first release | Conditional | doc05 Table 7 |
| ls | 14 | LiveGoals | `(CheckNow NagForBenFirst)` | library Statistics is outside the first release | library RationalArith is outside the first release | Refuted | doc05 Table 7 |
| ls | 15 | LiveGoals | `(CheckNow Cap3)` | library Statistics is outside the first release | library RationalArith is outside the first release | Refuted | doc05 Table 7 |
| ls | 16 | LiveGoals | `(CheckNow NagForCap3)` | library Statistics is outside the first release | library RationalArith is outside the first release | Refuted | doc05 Table 7 |
| ls | 17 | LiveGoals | `(CheckStatistic SaturateAtTwo (Method Symbolic))` | library Statistics is outside the first release | library RationalArith is outside the first release | Conditional | doc05 Table 7 |
| ls | 18 | LiveGoals | `(CheckNow TwoForBoth)` | library Statistics is outside the first release | library RationalArith is outside the first release | Refuted | doc05 Table 7 |
| ls | 19 | LiveGoals | `(CheckStatistic SaturateAtThree (Method Symbolic))` | library Statistics is outside the first release | library RationalArith is outside the first release | Conditional | doc05 Table 7 |
| ls | 20 | LiveGoals | `(CheckStatistic Deadline (Method Symbolic))` | library Statistics is outside the first release | library RationalArith is outside the first release | Conditional | doc05 Table 7 |
| wx | 1 | WMTMStore | `(CheckStatistic EventStat (Method Symbolic))` | library Statistics is outside the first release | library RationalArith is outside the first release | Conditional | doc06 Table 5 |
| wx | 2 | WMTMStore | `(CheckStatistic JointStat (Method Symbolic))` | library Statistics is outside the first release | library RationalArith is outside the first release | Conditional | doc06 Table 5 |
| wx | 3 | WMTMStore | `(CheckStatistic NagIndex (Method Symbolic))` | library Statistics is outside the first release | library RationalArith is outside the first release | Conditional | doc06 Table 5 |
| wx | 4 | WMTMStore | `(CheckNow WindowView)` | library Statistics is outside the first release | library RationalArith is outside the first release | Refuted | doc06 Table 5 |
| wx | 5 | WMTMStore | `(CheckUpdates WindowView)` | library Statistics is outside the first release | library RationalArith is outside the first release | Refuted | doc06 Table 5 |
| wx | 6 | WMTMStore | `(CheckStatistic Records (Method Lift))` | library Statistics is outside the first release | library RationalArith is outside the first release | Conditional | doc06 Table 5 |
| wx | 7 | WMTMStore | `(CheckStatistic EngineIndex (Method Lift))` | library Statistics is outside the first release | library RationalArith is outside the first release | Conditional | doc06 Table 5 |
| wx | 8 | WMTMStore | `(CheckStatistic NagIndexByKey (Method Lift))` | library Statistics is outside the first release | library RationalArith is outside the first release | Conditional | doc06 Table 5 |
| wx | 9 | WMTMRelease | `(CheckStatistic JointCarried (Method Symbolic))` | library Statistics is outside the first release | library RationalArith is outside the first release | InvalidInput (missing: the step for snooze) | doc06 Table 10 |
| wx | 10 | WMTMRelease | `(CheckNow CarriedIndex)` | library Statistics is outside the first release | library RationalArith is outside the first release | Refuted | doc06 Table 10 |
| wx | 11 | WMTMRelease | `(CheckStatistic RecordS (Method Symbolic))` | library Statistics is outside the first release | library RationalArith is outside the first release | Conditional | doc06 Table 10 |
| wx | 12 | WMTMRelease | `(CheckStatistic JointS (Method Symbolic))` | library Statistics is outside the first release | library RationalArith is outside the first release | Conditional | doc06 Table 10 |
| wx | 13 | WMTMRelease | `(CheckStatistic NagTwoIndex (Method Symbolic))` | library Statistics is outside the first release | library RationalArith is outside the first release | Conditional | doc06 Table 10 |
| wx | 14 | WMTMRelease | `(CheckNow TwoForThree)` | library Statistics is outside the first release | library RationalArith is outside the first release | Refuted | doc06 Table 10 |
| wx | 15 | WMTMRelease | `(CheckStatistic NagThreeIndex (Method Symbolic))` | library Statistics is outside the first release | library RationalArith is outside the first release | Conditional | doc06 Table 10 |
| wx | 16 | WMTMRelease | `(CheckStatistic RebuildFromRecords (Method Symbolic))` | library Statistics is outside the first release | library RationalArith is outside the first release | Conditional | doc06 Table 10 |
| wx | 17 | WMTMRelease | `(CheckStatistic RebuildEngineIndex (Method Symbolic))` | library Statistics is outside the first release | library RationalArith is outside the first release | Conditional | doc06 Table 10 |
| wx | 18 | WMTMRelease | `(CheckStatistic EngineIndexS (Method Lift))` | library Statistics is outside the first release | library RationalArith is outside the first release | Conditional | doc06 Table 10 |
| wx | 19 | WMTMRelease | `(CheckStatistic NagIndexS (Method Lift))` | library Statistics is outside the first release | library RationalArith is outside the first release | Conditional | doc06 Table 10 |

Count: 37 rows (ls 18, wx 19). Every one also needs RationalArith (release stops there; beyond admits it since step 9).

## Related rows that are not in the list (first refusal is something else)

| doc | row | module | request | beyond now | document answer | source |
|---|---|---|---|---|---|---|
| ex1 | 45 | AgentMemory | `(CheckBehavioral Grid6 (Within (Rat 1 5)))` | Unsupported: library Parallel is outside the first release | Checked | doc03 Table 8 |
| ex1 | 46 | AgentMemory | `(CheckBehavioral Fewest6 (Within (Rat 1 5)))` | Unsupported: library Parallel is outside the first release | Checked (inferred: product rule, Fewest is within 1/5; 26.4 bits) | doc03 l.959 + Table 7 |
| ex1 | 47 | AgentMemory | `(MeasureBehavioral Grid6 (Discount (Rat 9 10)))` | Unsupported: library Parallel is outside the first release | not stated (no discounted Grid6 value given) | doc03 s3.9 |
| ls | 9 | LiveOpenItems | `(CheckStatistic EngineAsItems (Method Lift))` | InvalidInput: Keyed EngineAsItems: field Item: statistic EngineStat is of EngineTime, not of ItemTime (the Store's item mach | InvalidInput | doc05 Table 5 |
| ls | 10 | LiveEvidence | `(CheckStatistic FirstOrMore (Method Symbolic))` | Unsupported: library BoundedSets is outside the first release | Conditional | doc05 l.1385 |
