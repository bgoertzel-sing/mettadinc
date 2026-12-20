# Plain same-file imports (beyond release)

Worked examples step 14 (T-RESIDUE), Do item 3. Built beyond release only (`--beyond-release`). Release 1 is unchanged.

## Why

doc03 ex1 `GentleMemory` begins with `(Import BeliefMemory (Only Count Belief Status strength confidence status add-pos add-neg Dist01 tv-grid-20 ...))` and builds its `Decide` and `Report` machines from these imported maps. Until now, the engine inlined a same-file `Import` in only two cases: a module with `(Use Contracts)` or `(Use Transfers)` (M6, `api.c` `m6_inline_imports`), or a module with `(Use Families)` (`families.c`, with the scoping of `docs/IMPORT-SCOPE.md`). GentleMemory uses only `NatArith`. Its imported maps were therefore missing, and every request on its machines came back "Machine Report is outside the M2 fragment" (ex1 rows 22-44).

The spec grammar has `import ::= (Use library+) | (Import module-ref (Only name+))` for every module, with no library condition (`docs/IMPORT-SCOPE.md` quotes it).

## Rule

In beyond mode, a module that uses neither Contracts/Transfers nor Families has its same-file `(Import M (Only ..))` inlined by the existing M6 rule. That rule copies the Only-named Carrier, Map and Tolerance declarations and the helpers they need, and renames a helper that clashes with a local declaration. Families modules keep their own import path. A name the module uses but does not import (not on the Only list) is still undeclared: InvalidInput.

**ours**: the choice of the M6 rule (and not the Families one) for these modules. The two rules agree on every document module they both cover. The Families one also elaborates `For`, which these modules do not use.

Exception: when an `Only` list names a `Machine` declared in the home module, the import keeps the path it had before. The M6 rule does not copy Machines, so inlining such an import would lose the machine. The validation fixture `forty_bits.metta` has such a module: `FortyBitsScreens` imports `ZeroMachine` and `ParityMachine`, and its `ClockRates` rows answer as at the start commit: Checked beyond release, and at release Unsupported (library Discovery is outside the first release). The bytediff of step 5 caught this. The gates check it as a regression row.

## Which document modules

Only two document modules have a same-file Import and none of Contracts, Transfers or Families: GentleMemory and AgentMemory, both in doc03 ex1. AgentMemory uses `Parallel` and is still refused at admission (Decision 4).

Gates: `tests/dcalc/wx_residue/run_plainimport.py`. Its canary is `fixtures/plain_import_canary.metta`, and it checks the GentleMemory rows against doc03 Tables 5 and 8.

## InduceApprox through a horizon (ex1 row 41)

With the import in place, row 41, `(InduceApprox RoundedTV20 (Horizon (Steps 4)))`, came back InvalidInput because InduceApprox took no `Horizon` field. In beyond mode, `(Horizon (Steps h))` is now accepted (h a literal integer from 0 to 4096, as in MeasureBehavioral). The arrow defect of the induced machine is then the behavioral distance through horizon h on the disjoint union of the states and the classes. The value carries `(Horizon (Steps h))`. doc03 l.847: "The drift is 3/22, 3/22, 3/20 and 6/35 at horizons one to four"; the gate checks 6/35 at h = 4.

**ours**: the class representatives and the radius stay those of the unbounded distance. Only the arrow defect is taken through the horizon, because the doc03 sentence speaks of the drift (the defect) by horizon and gives a single radius, 6/35. In release mode the field is refused as before (InvalidInput).

Not built here: `(Objective Codes)` and `(Family F)` in WeakestWithin. Rows 34-36 (BestBuckets, BestGrid, Fewest) therefore answer InvalidInput. The start commit gives the same refusal on the ex1 BeliefMemory rows FewestAtFifth and FewestAtHalf. The gate lists the three rows as divergences.
