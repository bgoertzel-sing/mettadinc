# Statistics library and CheckStatistic (T-STATS, worked examples step 13)

Beyond the first release only (`--beyond-release`). Release mode is unchanged and still answers
"library Statistics is outside the first release". Every number is an exact rational (GMP-backed
`DcQ`, docs/RATIONALS.md). There is no floating point in the check.

## What the documents say

- W05 = docs/e0/docs/05_live_memory_part2/mettadinc_live_memory.txt.
- l.1075, 1100, 1114: `(Use RationalArith Families Statistics)`, `Statistic`, `Store`, `Keyed`, `View`
  are marked "PROPOSED". The ls/wx registry patches already carry them in both registries; only the
  release gate (`M4_LIBS` in src/dcalc/admit.c) refused them.
- Definition 3.1 (l.373-381): a summary statistic of machine M with carrier X is an encoding
  s : X -> S, an abstract update step_a for every action family a (parameters P_a), a read map
  read_q for every query q and an abstract merge for every merge entry, such that for all
  x, y in X and p in P_a:
  (C) T_a(x, p) in X and m(x, y) in X; (R) o_q(x) = read_q(s(x)); (U) s(T_a(x, p)) = step_a(s(x), p);
  (M) s(m(x, y)) = mstep_m(s(x), s(y)).
- l.477-481: CheckStatistic makes one closed and one step obligation for each action entry,
  one read obligation for each query, and one closed and one merge obligation for each merge entry.
  If a Step, Read or MergeStep is missing, the answer is InvalidInput.
- Table 1 (l.503-527): Symbolic hands the negation of each obligation to a solver. Unsat for every
  obligation gives Conditional on the solver, until a proof is checked. A model gives Refuted with a
  replayed witness. A model with irrational values, or the solver's limit, gives Unknown. Testing
  never gives Checked.
- Proposition 4.3 and l.655-668 (Lift): a Keyed index lifts the item statistic to the store.
  The premise is checked, not assumed. The item statistic must be a statistic of the Store's item
  machine. With (View V), V must have the store's states and (ActionsOf <item machine>), and the
  result is bound to V's queries alone. Anything else is InvalidInput.
- The reference evaluator ls_eval.py (check_statistic l.620-681, check_lift l.697-730) is the
  operational reading followed here: obligation names, Step label/parameter matching, and the Lift
  binding. Its `entries` (l.524-534) resolves `(Like N)` first: a Like machine has N's Action,
  Observe and Merge entries, in place of its own (the core model reads Like the same way,
  model.c admit_like). CheckStatistic does the same, through chains of Like; a chain longer than
  8 links (or a cycle) is Unsupported, and a Like naming no declared machine is InvalidInput.
  Canary rows LikeGood, LikeEdge and LikeBare (machine ML = (Like M)) and the mutant like_ignored
  guard this (review 1, finding F1).

## Our rules (not fixed by the documents)

1. Decision procedure (ours). This host has no cvc5 or Z3, and the proof backend (docs/PROOF-BACKEND.md)
   is SAT/BDD over bit-vectors. src/dcalc/ops_stats.c therefore decides each negated obligation
   itself. It symbolically evaluates the module's maps (in the module that declares each map or
   carrier, as in docs/IMPORT-SCOPE.md) into a term over rational, Bool and enumerated-symbol
   variables. It enumerates the Bool/symbol variables and rewrites Min/Max to If. It then
   case-splits on linear comparisons (DPLL over atoms; the innermost If's condition always
   offers one) and prunes every branch by Fourier-Motzkin elimination over exact rationals,
   strict and non-strict inequalities alike. The procedure is complete for quantifier-free
   linear rational arithmetic, so "irrational model" never makes it answer Unknown. A model is
   read off by back-substitution.
   Reason: the documents' solvers are unavailable, and the obligations here are linear.
2. Status (ours, conservative). If every obligation is unsat, the answer is Conditional. The
   assumption is `(TrustedBackend dcalc-lra stats-1 FourierMotzkin)`: our procedure is not
   proof-checked, so it is in the same position as the documents' unchecked cvc5. CheckStatistic
   never answers Checked or Estimated.
3. Refuted only with a replayed witness (ours). Each model is re-evaluated by plain substitution
   into the obligation, independently of the elimination. If the replay does not confirm the
   violation, the answer is Unknown.
4. Fragment (ours). The following answer Unsupported with a precise reason: a product of two
   non-constant terms (nonlinear), division by a non-constant, an operator outside
   {Add Sub Mul-by-constant Div-by-constant Min Max If And Or Not Eq Le Lt Tuple}, a Cases
   pattern other than a variable, a literal or a Tuple of these, a Symbol variable over a
   non-enumerated carrier, or the search caps (StatsBranches = 100000 case splits, 512 constraints per branch,
   20000 constraints per elimination stage; reaching one gives Unknown for that obligation).
   `(Method Exhaustive)` (registered) is Unsupported: not implemented here.
5. Parameter families (ours, scope). The Families elaborator refuses a machine with
   `(For $d Days)` over an infinite carrier (C-FOR-NONSYM). CheckStatistic reads the module source
   instead, and treats p in P_a as one more universally quantified variable, as Definition 3.1
   does. No other request changes: CheckNow, CheckUpdates and every other request on these modules
   still stop on the For refusal (T-FOR-NONSYM is out of scope).
6. Lift (ours where ls_eval is silent): a Lift answer carries the item statistic's own status and
   obligations, with a binding (Store, ItemMachine, BoundTo, Queries, Premise). It is never
   stronger than the premise.
7. Out of scope (stop-lines): BoundedSets and Parallel stay outside (ls 10, ex1 45-47 unchanged),
   and so does any For over a non-symbol carrier outside CheckStatistic.
