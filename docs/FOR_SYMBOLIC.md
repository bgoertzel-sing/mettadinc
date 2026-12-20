# Symbolic `(For $v C)` over non-symbol carriers (beyond release)

Worked examples step 15 (T-FOR-NONSYM). This is built beyond release only (`--beyond-release`), as andy decided on 2026-12-19: "YES, build the symbolic For over infinite sets, beyond release only. Undecided cases stay Unsupported." Release 1 is unchanged. There, a machine with `(For $v C)` over a carrier that is not an enumerated symbol carrier is still refused by the Families elaborator ("Families: (For $v C) on a machine entry needs a symbol carrier C").

W05 = docs/e0/docs/05_live_memory_part2/mettadinc_live_memory.txt, W06 = docs/e0/docs/06_wmtm_worked_example/mettadinc_wmtm_worked_example.txt.

## Source (Ben's documents)

- W05 l.361-368, Machines on real carriers: "carriers are not enumerated. A carrier is declared by a type and, where needed, a predicate". "Actions come in families indexed by parameters: waiting d days, for every d >= 0, is one action family Twait : X x Q>=0 -> X, declared as (Action (wait $d) (wait $d) (For $d Days))".
- W05 l.423-431, Remark 3.3: (R) is "the current defect delta_now of the encoding is zero", and (U) is "the update defect delta_upd is zero". "On a symbolic carrier ... the certificate form is one identity per action and per query over a single state, a universally quantified formula that a decision procedure handles directly."
- W05 l.461: "On an infinite carrier there is no general algorithm. The approach here is to ... check ... with a solver".
- The expected answers come from W05 Table 5 (l.1223-1236) for CheckNow/CheckUpdates WindowView, W05 Table 7 (l.1592-1608) for the LiveGoals CheckNow rows, W06 Table 5 (l.589-598) and W06 Table 10 (l.1778-1793). Each table says "Conditional means: established by cvc5, with Z3 agreeing" (W05 l.1236).

## Semantics

The bound variable of `(For $v C)` is universally quantified over C. The obligations are formulas over symbolic states and parameters. The engine never enumerates C or any prefix of it. The formulas are decided by step 13's exact procedure dcalc-lra (docs/STATISTICS.md): enumeration of Bool and symbol values, splitting on If/Min/Max/disjunction, and Fourier-Motzkin elimination over exact rationals. It uses no floating point.

For `(Representation R (Of M) (Encode e))` on a machine M whose entries have `(For ..)` over such carriers:

- `(CheckNow R)` means (R) with zero current defect. For every query q of M, the negation of `forall x, y in X: e(x) = e(y) -> o_q(x) = o_q(y)` is decided.
- `(CheckUpdates R)` means (U) with zero update defect. For every action family a, with the parameters p of its For fields, the negation of `forall x, y in X, p in C: e(x) = e(y) -> e(T_a(x, p)) = e(T_a(y, p))` is decided. A closure obligation `forall x in X, p in C: T_a(x, p) in X` is checked first.

X is the machine's States carrier, and membership is given by its Product/Subset/Enum/All declaration, read as a formula. A Subset predicate such as `nonnegative`, `unit` or `bit` becomes a conjunct of the formula. A finite predicate subset such as Bit is decided the same way, not enumerated.

- If a negation has a model, and the model replays to True by plain substitution into the formula, the answer is Refuted with that model as the witness.
- If every negation is unsatisfiable, the answer is Conditional with `(Assumptions (TrustedBackend dcalc-lra ..))`, `(Assurance (Ground TrustedBackend) (Replayed False))`, as for CheckStatistic. It is never Checked, because the backend is not proof-checked. This matches the documents' "Conditional on cvc5".
- If the procedure reaches a limit, the answer is Unknown.

## What answers Unsupported (with the reason)

- A term outside the fragment: non-linear products of two variables, or a carrier form that is not All/Enum/Subset/Product. The doc05 arbitration rows are an example: their evidence update "multiplies the state variable c by the parameter lambda" (W05 l.1733-1735).
- A carrier of type Int or Nat, for example a parameter `(For $k N)` with `(Carrier N (Of Int) (All))`. (ours: dcalc-lra is linear rational arithmetic. Integer arithmetic is not built, and reading Int as Rational would not be sound.)
- A request other than CheckNow and CheckUpdates on such a machine: CheckSimulation, CheckSafety, CheckBlockPartition and CheckImplementation. These stay Unsupported with a reason naming the request. See RESIDUE.md for the next cause of each row.
- A machine with Merge entries, or a Representation with fields other than Of and Encode (for example Under, a law). (ours: the documents give no symbolic reading of these in the For rows.)
- Parallel and BoundedSets are still refused before this path is reached (Decision 4).

## Rules that are ours

- Only the request kinds above are routed to the symbolic path, and only when the release path's answer is exactly the Families refusal of For over a non-symbol carrier. Reason: every other row and both release outputs stay byte-identical to the start commit.
- The closure obligation in CheckUpdates. If it is satisfiable, the answer is InvalidInput with the replayed state and parameter. Reason: the update defect is defined only for maps into X, and the finite path refuses such a machine at admission.
- The witness form `(Witness (Obligation ..) (Values (name value) ..))`, with values as exact rationals, Bools and symbols. It has the same form as the CheckStatistic witness. Our witnesses need not be the documents' hand-designed ones. W05 l.1194-1195 says the solvers "found others of the same shape".
- The obligation names: `now q` for each query, and `closed a` and `update a` for each action family.

## Gates

- `tests/dcalc/wx_fornonsym/run_fornonsym.py` checks:
  - a canary with known answers in both modes (`fixtures/fn_canary.metta`). `Le5` is refuted only by a parameter above 1000, so no finite prefix of the carrier finds it;
  - a first-release fixture (`fn_release.metta`), whose release answer stays the Families refusal;
  - the stop-lines (`fn_stoplines.metta`);
  - the 22 document rows in both modes. Every Refuted witness is replayed independently by Ben's reference evaluator `ls_eval.py` on exact `Fraction` values (`replay_witness.py`);
  - that the added code names no declaration of the documents.
- Mutants: `tests/dcalc/wx_fornonsym/run_fornonsym_mutants.py`.
