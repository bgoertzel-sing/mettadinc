# IMPORT-NAMECLASH (step 12): rows whose first refusal is the (Import .. (Only ..)) name clash

Step 1, at start commit 4061bc5, beyond mode. Source: the committed e2e tables tests/dcalc/examples_e2e/out/*_beyond.tsv
(ex1 61, ex2 15, ex3 32, ex4 36, ls 37, mg 92, wx 33 rows; 306 in all), searched for the reason text emitted by
src/dcalc/families.c imp_deps: "Families: (Import M (Only ..)): N, which the imported D uses, is also declared in this module".

| doc | row | module | request | first refusal (beyond) | release |
|---|---|---|---|---|---|
| ls | 21 | LiveArbitration | `(CheckSimulation StutterWeighted)` | Families: (Import ClaimArbitration (Only ..)): Claim, which the imported Weighted uses, is also declared in this module | Unsupported: library RationalArith is outside the first release |
| ls | 22 | LiveArbitration | `(CheckSimulation StutterNormFirst)` | Families: (Import ClaimArbitration (Only ..)): Claim, which the imported Weighted uses, is also declared in this module | Unsupported: library RationalArith is outside the first release |
| ls | 23 | LiveArbitration | `(CheckSafety NormFirst (Never (Shows unlawful True)) (Via StutterNormFirst) (Init live-start))` | Families: (Import ClaimArbitration (Only ..)): Claim, which the imported Weighted uses, is also declared in this module | Unsupported: library RationalArith is outside the first release |
| ls | 24 | LiveArbitration | `(CheckSafety Weighted (Never (Shows unlawful True)) (Via StutterWeighted) (Init live-start))` | Families: (Import ClaimArbitration (Only ..)): Claim, which the imported Weighted uses, is also declared in this module | Unsupported: library RationalArith is outside the first release |

- ex1: 0 rows
- ex2: 0 rows
- ex3: 0 rows
- ex4: 0 rows
- mg: 0 rows
- wx: 0 rows
- ls: 4 rows (21-24, all LiveArbitration, (Import ClaimArbitration (Only Weighted NormFirst)), helper Claim)

No other row in any document has this cause. Release mode never reaches it (ls 21-24 stop earlier on RationalArith).

## Final accounting (head of this branch, rule of docs/IMPORT-SCOPE.md)

From tests/dcalc/examples_e2e/out/ls_beyond.tsv regenerated with the branch binary (before/after:
tests/dcalc/wx_importscope/before_after_e2e.txt). No row is newly answered; release is unchanged (RationalArith).

| doc | row | request | document answer | before (beyond) | after (beyond): next cause |
|---|---|---|---|---|---|
| ls | 21 | `(CheckSimulation StutterWeighted)` | Conditional (doc05 l.1728) | Unsupported, Import name clash (Claim) | Unsupported: "Families: (For $v C) on a machine entry needs a symbol carrier C" (T-FOR-NONSYM) |
| ls | 22 | `(CheckSimulation StutterNormFirst)` | Conditional (doc05 l.1728) | Unsupported, Import name clash (Claim) | Unsupported: same, T-FOR-NONSYM |
| ls | 23 | `(CheckSafety NormFirst .. (Via StutterNormFirst) ..)` | Conditional (doc05 l.1736) | Unsupported, Import name clash (Claim) | Unsupported: same, T-FOR-NONSYM |
| ls | 24 | `(CheckSafety Weighted .. (Via StutterWeighted) ..)` | Refuted (doc05 l.1744) | Unsupported, Import name clash (Claim) | Unsupported: same, T-FOR-NONSYM |

The (For $v C) carrier is LiveArbitration's `Unit`, a Rational subset (`(Action (evidence $l) (evidence $l) (For $l Unit))`
in RealWeighted and RealNormFirst). make_tables.py files this reason under its generic carrier class ("BUG: stochastic
reader rejects Reach carrier"), as it already did for LiveMotivation row 26 with the same reason; the class text is
make_tables' and is not changed here.
