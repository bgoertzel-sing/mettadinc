# Rows still Unsupported at head (beyond release)

Written by `tests/dcalc/wx_residue/make_residue.py` from `out/*_beyond.tsv` (worked examples step 14, T-RESIDUE).
One line per Unsupported row, with exactly one reason class:
(a) needs an artifact Ben said does not exist; (b) a library andy deferred (Parallel, BoundedSets);
(c) approved by andy 12-19, step 15 builds it (T-FOR-NONSYM); (d) other, with the missing piece and an estimate.
Class (d) pieces come from the refusal text. Where the refusal names only the declaration, the piece comes from the module source, and the line says "source reading".

## Counts

| document | a | b | c | d | total |
|---|---|---|---|---|---|
| ex1 (doc03 ex1) | 0 | 3 | 0 | 2 | 5 |
| ex2 (doc03 ex2) | 0 | 0 | 0 | 0 | 0 |
| ex3 (doc03 ex3) | 0 | 0 | 0 | 0 | 0 |
| ex4 (doc03 ex4) | 0 | 0 | 0 | 0 | 0 |
| ls (doc05) | 0 | 1 | 0 | 4 | 5 |
| mg (doc04) | 0 | 0 | 0 | 0 | 0 |
| wx (doc06) | 0 | 0 | 0 | 0 | 0 |
| all | 0 | 4 | 0 | 6 | 10 |

## Rows

| doc | row | module | request | class | reason or missing piece | estimate |
|---|---|---|---|---|---|---|
| ex1 | 45 | AgentMemory | `(CheckBehavioral Grid6 (Within (Rat 1 5)))` | b | library Parallel (Decision 4: "Parallel and BoundedSets still wait") | - |
| ex1 | 46 | AgentMemory | `(CheckBehavioral Fewest6 (Within (Rat 1 5)))` | b | library Parallel (Decision 4: "Parallel and BoundedSets still wait") | - |
| ex1 | 47 | AgentMemory | `(MeasureBehavioral Grid6 (Discount (Rat 9 10)))` | b | library Parallel (Decision 4: "Parallel and BoundedSets still wait") | - |
| ex1 | 50 | ReceiptLedger | `(MeasureBehavioral Counts)` | d | behavioral (word) defects on a machine with Merge ports: the M2 words are Action words; the documents give no word semantics for Merge | 1-2 days once the semantics is written |
| ex1 | 57 | ReceiptLedger | `(CheckBehavioral Compacted (Within (Rat 1 10)))` | d | behavioral (word) defects on a machine with Merge ports: the M2 words are Action words; the documents give no word semantics for Merge | 1-2 days once the semantics is written |
| ls | 10 | LiveEvidence | `(CheckStatistic FirstOrMore (Method Symbolic))` | b | library BoundedSets (Decision 4: "Parallel and BoundedSets still wait") | - |
| ls | 21 | LiveArbitration | `(CheckSimulation StutterWeighted)` | d | symbolic CheckSimulation over a For family on a real carrier: (Matching Stutter) simulation obligations, two of them nonlinear (the evidence update multiplies the state c by the parameter lambda, W05 l.1733-1735), which dcalc-lra (linear) cannot decide; CheckSafety transfers along that simulation | 3-5 days (needs a nonlinear procedure) |
| ls | 22 | LiveArbitration | `(CheckSimulation StutterNormFirst)` | d | symbolic CheckSimulation over a For family on a real carrier: (Matching Stutter) simulation obligations, two of them nonlinear (the evidence update multiplies the state c by the parameter lambda, W05 l.1733-1735), which dcalc-lra (linear) cannot decide; CheckSafety transfers along that simulation | 3-5 days (needs a nonlinear procedure) |
| ls | 23 | LiveArbitration | `(CheckSafety NormFirst (Never (Shows unlawful True)) (Via StutterNormFirst) (Init live-start))` | d | symbolic CheckSafety over a For family on a real carrier: (Matching Stutter) simulation obligations, two of them nonlinear (the evidence update multiplies the state c by the parameter lambda, W05 l.1733-1735), which dcalc-lra (linear) cannot decide; CheckSafety transfers along that simulation | 3-5 days (needs a nonlinear procedure) |
| ls | 24 | LiveArbitration | `(CheckSafety Weighted (Never (Shows unlawful True)) (Via StutterWeighted) (Init live-start))` | d | symbolic CheckSafety over a For family on a real carrier: (Matching Stutter) simulation obligations, two of them nonlinear (the evidence update multiplies the state c by the parameter lambda, W05 l.1733-1735), which dcalc-lra (linear) cannot decide; CheckSafety transfers along that simulation | 3-5 days (needs a nonlinear procedure) |

## Refused WeakestWithin forms that no document row uses (docs/WEAKEST_CODES.md)

| form | answer | missing piece |
|---|---|---|
| `(Objective Codes)` with `(Search Greedy)` | Unsupported | the documents define greedy search for the weakness objective only |
| `(Family F)` with `(Kind Radius)`, `(Search Greedy)` or the weakness objective | Unsupported | the documents run families with the codes objective only |
| `(IntervalProduct C C (Tied False))` or two different carriers | Unsupported | 2^30 members at ex1 size: needs a search that is not enumeration |
| a family with no member within the bound | Unsupported | an answer form for an empty frontier |
| `(Objective Codes)` where the clique is smaller than the fewest codes and no proof backend is configured | Unsupported | the pinned solver and checker |
