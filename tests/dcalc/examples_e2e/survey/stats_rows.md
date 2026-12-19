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

## Final accounting (wx-stats head, beyond mode)

Release is unchanged: every row still stops at RationalArith. Source: doc05_live_memory.md and doc06_wmtm_worked_example.md, regenerated at the branch binary.

| doc | row | request | document | after (beyond) | class | answer reason or next cause |
|---|---|---|---|---|---|---|
| ls | 1 | `(CheckStatistic EventStat (Method Symbolic))` | Conditional | Conditional | match | 6 obligations, each negation unsatisfiable by dcalc-lra (exact Fourier-Motzkin, not proof-checked) |
| ls | 2 | `(CheckStatistic JointStat (Method Symbolic))` | Conditional | Conditional | match | 6 obligations, each negation unsatisfiable by dcalc-lra (exact Fourier-Motzkin, not proof-checked) |
| ls | 3 | `(CheckStatistic EngineStat (Method Symbolic))` | Conditional | Conditional | match | 5 obligations, each negation unsatisfiable by dcalc-lra (exact Fourier-Motzkin, not proof-checked) |
| ls | 4 | `(CheckNow WindowView)` | Refuted | Unsupported | GAP | Families: (For $v C) on a machine entry needs a symbol carrier C |
| ls | 5 | `(CheckUpdates WindowView)` | Refuted | Unsupported | GAP | Families: (For $v C) on a machine entry needs a symbol carrier C |
| ls | 6 | `(CheckStatistic EventIndex (Method Lift))` | Conditional | Conditional | match | 6 obligations, each negation unsatisfiable by dcalc-lra (exact Fourier-Motzkin, not proof-checked) |
| ls | 7 | `(CheckStatistic JointIndex (Method Lift))` | Conditional | Conditional | match | 6 obligations, each negation unsatisfiable by dcalc-lra (exact Fourier-Motzkin, not proof-checked) |
| ls | 8 | `(CheckStatistic EngineIndex (Method Lift))` | Conditional | Conditional | match | 5 obligations, each negation unsatisfiable by dcalc-lra (exact Fourier-Motzkin, not proof-checked) |
| ls | 11 | `(CheckNow DaysLeft)` | Conditional | Unsupported | GAP | Families: (For $v C) on a machine entry needs a symbol carrier C |
| ls | 12 | `(CheckNow NagForDays)` | Refuted | Unsupported | GAP | Families: (For $v C) on a machine entry needs a symbol carrier C |
| ls | 13 | `(CheckNow BenFirst)` | Conditional | Unsupported | GAP | Families: (For $v C) on a machine entry needs a symbol carrier C |
| ls | 14 | `(CheckNow NagForBenFirst)` | Refuted | Unsupported | GAP | Families: (For $v C) on a machine entry needs a symbol carrier C |
| ls | 15 | `(CheckNow Cap3)` | Refuted | Unsupported | GAP | Families: (For $v C) on a machine entry needs a symbol carrier C |
| ls | 16 | `(CheckNow NagForCap3)` | Refuted | Unsupported | GAP | Families: (For $v C) on a machine entry needs a symbol carrier C |
| ls | 17 | `(CheckStatistic SaturateAtTwo (Method Symbolic))` | Conditional | Conditional | match | 5 obligations, each negation unsatisfiable by dcalc-lra (exact Fourier-Motzkin, not proof-checked) |
| ls | 18 | `(CheckNow TwoForBoth)` | Refuted | Unsupported | GAP | Families: (For $v C) on a machine entry needs a symbol carrier C |
| ls | 19 | `(CheckStatistic SaturateAtThree (Method Symbolic))` | Conditional | Conditional | match | 6 obligations, each negation unsatisfiable by dcalc-lra (exact Fourier-Motzkin, not proof-checked) |
| ls | 20 | `(CheckStatistic Deadline (Method Symbolic))` | Conditional | Conditional | match | 5 obligations, each negation unsatisfiable by dcalc-lra (exact Fourier-Motzkin, not proof-checked) |
| wx | 1 | `(CheckStatistic EventStat (Method Symbolic))` | Conditional | Conditional | match | 6 obligations, each negation unsatisfiable by dcalc-lra (exact Fourier-Motzkin, not proof-checked) |
| wx | 2 | `(CheckStatistic JointStat (Method Symbolic))` | Conditional | Conditional | match | 6 obligations, each negation unsatisfiable by dcalc-lra (exact Fourier-Motzkin, not proof-checked) |
| wx | 3 | `(CheckStatistic NagIndex (Method Symbolic))` | Conditional | Conditional | match | 5 obligations, each negation unsatisfiable by dcalc-lra (exact Fourier-Motzkin, not proof-checked) |
| wx | 4 | `(CheckNow WindowView)` | Refuted | Unsupported | GAP | Families: (For $v C) on a machine entry needs a symbol carrier C |
| wx | 5 | `(CheckUpdates WindowView)` | Refuted | Unsupported | GAP | Families: (For $v C) on a machine entry needs a symbol carrier C |
| wx | 6 | `(CheckStatistic Records (Method Lift))` | Conditional | Conditional | match | 6 obligations, each negation unsatisfiable by dcalc-lra (exact Fourier-Motzkin, not proof-checked) |
| wx | 7 | `(CheckStatistic EngineIndex (Method Lift))` | Conditional | Conditional | match | 6 obligations, each negation unsatisfiable by dcalc-lra (exact Fourier-Motzkin, not proof-checked) |
| wx | 8 | `(CheckStatistic NagIndexByKey (Method Lift))` | Conditional | Conditional | match | 5 obligations, each negation unsatisfiable by dcalc-lra (exact Fourier-Motzkin, not proof-checked) |
| wx | 9 | `(CheckStatistic JointCarried (Method Symbolic))` | InvalidInput (missing: the step for snooze) | InvalidInput | match (negative fixture) | Statistic JointCarried lacks Step snooze (doc05 l.479: InvalidInput) |
| wx | 10 | `(CheckNow CarriedIndex)` | Refuted | Unsupported | GAP | Families: (For $v C) on a machine entry needs a symbol carrier C |
| wx | 11 | `(CheckStatistic RecordS (Method Symbolic))` | Conditional | Conditional | match | 8 obligations, each negation unsatisfiable by dcalc-lra (exact Fourier-Motzkin, not proof-checked) |
| wx | 12 | `(CheckStatistic JointS (Method Symbolic))` | Conditional | Conditional | match | 8 obligations, each negation unsatisfiable by dcalc-lra (exact Fourier-Motzkin, not proof-checked) |
| wx | 13 | `(CheckStatistic NagTwoIndex (Method Symbolic))` | Conditional | Conditional | match | 7 obligations, each negation unsatisfiable by dcalc-lra (exact Fourier-Motzkin, not proof-checked) |
| wx | 14 | `(CheckNow TwoForThree)` | Refuted | Unsupported | GAP | Families: (For $v C) on a machine entry needs a symbol carrier C |
| wx | 15 | `(CheckStatistic NagThreeIndex (Method Symbolic))` | Conditional | Conditional | match | 7 obligations, each negation unsatisfiable by dcalc-lra (exact Fourier-Motzkin, not proof-checked) |
| wx | 16 | `(CheckStatistic RebuildFromRecords (Method Symbolic))` | Conditional | Conditional | match | 7 obligations, each negation unsatisfiable by dcalc-lra (exact Fourier-Motzkin, not proof-checked) |
| wx | 17 | `(CheckStatistic RebuildEngineIndex (Method Symbolic))` | Conditional | Conditional | match | 7 obligations, each negation unsatisfiable by dcalc-lra (exact Fourier-Motzkin, not proof-checked) |
| wx | 18 | `(CheckStatistic EngineIndexS (Method Lift))` | Conditional | Conditional | match | 8 obligations, each negation unsatisfiable by dcalc-lra (exact Fourier-Motzkin, not proof-checked) |
| wx | 19 | `(CheckStatistic NagIndexS (Method Lift))` | Conditional | Conditional | match | 7 obligations, each negation unsatisfiable by dcalc-lra (exact Fourier-Motzkin, not proof-checked) |

Totals over the 37 rows: Conditional (match) 23; InvalidInput (match (negative fixture)) 1; Unsupported (GAP) 13.
