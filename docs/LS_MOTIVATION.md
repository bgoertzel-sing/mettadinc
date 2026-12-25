# Symbolic CheckBlockPartition and graded CheckImplementation over real states (beyond release)

Worked examples step 21 (T-LS-MOTIVATION). Rows ls 26-30 of doc05 (module LiveMotivation). Built beyond release only (`--beyond-release`), on top of step 15's symbolic For path (docs/FOR_SYMBOLIC.md) and its decision procedure dcalc-lra (exact Fourier-Motzkin over rationals, Bool and enumerated-symbol splitting, no floating point). Release answers are unchanged.

W03 = docs/e0/docs/03_four_worked_examples/mettadinc_worked_examples.txt, W04 = docs/e0/docs/04_omega_memory_goals_part1/mettadinc_omega_memory_goals.txt, W05 = docs/e0/docs/05_live_memory_part2/mettadinc_live_memory.txt, G = docs/e0/docs/02_cetta_implementation_guide/mettadinc_cetta_implementation_guide.txt. "bundle l.N" is a line of doc05's validation_bundle/live_memory.metta.

## Source (Ben's documents)

- The rows: bundle l.450-455 (W05 l.1860-1865). Expected answers, W05 l.1869-1886: SafeFloor Conditional; SafePlain Refuted, with a counterexample to induction (1/2, 3/4, 0, 0, 1, 0) and a reachable run "novel, not risky" then four cycles; OrderSwapGoals (Grade 1 (Rat 9 10)) Conditional, (Grade 1 (Rat 4 5)) Refuted (witness difference 107/130); OrderSwapSettled (Grade 1 0) Conditional.
- Inductive invariants, W03 l.1258-1264: "A set I that contains the start configuration and is closed under every action is an inductive invariant; it contains every reachable configuration, and if it lies inside the block, coverage holds. ... A satisfiable answer is a counterexample to induction ... It may be unreachable, so it does not refute". W03 l.4459-4462: the Invariant field is "checked to contain the initial states and to be closed under every action, then used to discharge the universal obligations". G l.568-572: the partition obligations (coverage, disjointness, membership, constancy, stability, closure), and "For a reachability scope, universal obligations are proved on an inductive invariant".
- The budget, W03 l.4463-4464: Unrollings is a "Bounded search depth for reachable counterexamples when an inductive argument fails; a work limit, never a semantic horizon". W03 l.1448-1458: an induction failure with no reachable violation within the budget is Unknown, with the counterexample to induction and the search size. W04 l.431-432: a BlockPartition on reachable states "proves a safety property or returns the shortest run that violates it".
- Implementation contracts, W04 l.434: "d(f^(x^), f(x)) <= L d(x^, x) + eta over audited pairs". The Pairs field, W04 l.3745-3750: "A map from ordered audit pairs (x-hat, x) to Bool; only pairs it accepts are audited". Meet of Pullbacks of OneMinusAbsoluteDifference: the distance is the largest coordinate difference (bundle l.429-434, "Sup"/"GoalSup").

## Semantics: CheckBlockPartition P (Of M) [(Budget (Unrollings k))]

Applies when M's States carrier is `(Reach M0 (From s ..))` over a type the step 15 fragment reads, and the release path's answer is the Families refusal of For over a non-symbol carrier (the same trigger as step 15). C is the States carrier of M0; the actions and observations are M's, with `Like` followed as in step 15, and M must have the same action entries as M0. J is the Invariant map if P has one, else true. Every universal obligation below is negated and decided by dcalc-lra over a symbolic x in C, and over every action parameter in its For carrier:

1. Init: C(s) and J(s) for every start s. Ground: decided by evaluation.
2. Step (one per action family a): C(x), J(x), p in its carriers, and not (C(T_a(x,p)) and J(T_a(x,p))). This is closure and induction together. If 1 and 2 hold, I = C and J contains every reachable state (W03 l.1260).
3. On I (G l.568-572): Coverage (some block holds), Disjointness (no two blocks hold), Constancy (x in I and in block B gives every observation the value it has at B's representative), Stability (x in I and in block B gives T_a(x,p) in the block that B's Successor names for a; `Any` matches every action). Membership: each block's representative is in C and in its block (ground), and is reachable: it is a start state or the search below reaches it (G l.571-572, existential obligations "need reachability words").

- All negations unsatisfiable: Conditional with `(Assumptions (TrustedBackend dcalc-lra ..))`, `(Assurance (Ground TrustedBackend) (Replayed False))`, as in step 15. Never Checked: the backend is not proof-checked.
- A negation of 1-3 satisfiable: a counterexample to induction, which may be unreachable, so it never refutes by itself (W03 l.1262-1264). With a Budget, the reachable states are searched (below). A reachable violation is Refuted with the run. No reachable violation within the bound is Unknown, with the counterexample to induction and the search size, as W03 l.1448-1458. Without a Budget it is Unknown with the counterexample to induction and no search.
- A representative outside its block or C (Membership) is Refuted at once, by evaluation. One not shown reachable gives Unknown.
- A start state outside C is InvalidInput. A reachable state outside C is InvalidInput with its run, as step 15's closure obligation.

Bounded search: breadth first from the start states under every action and every parameter value, at most k actions, every state an exact rational tuple, duplicates merged by exact equality. It is exhaustive up to the bound, never sampled. At each reached state it checks, by evaluation, Coverage, Disjointness, Stability of each of its successors, and Constancy against the block's representative. The first violation in breadth-first order gives a shortest run (W04 l.431-432).

## Semantics: CheckImplementation I (Grade L eta)

I = (Implementation (Ideal f) (Actual g) (Audit A) (InputDistance D) (OutputDistance E) [(Pairs P)]), L and eta rational constants >= 0. The claim (W04 l.434) is: for every ordered pair (xh, x) of A accepted by P, E(g(xh), f(x)) <= L D(xh, x) + eta. Its negation, exists xh, x in A with P((xh, x)) and E(g(xh), f(x)) > L D(xh, x) + eta, is one dcalc-lra query. Distances are terms, not enumerations: OneMinusAbsoluteDifference gives min(1, |p - q|) with |p - q| = Max(p - q, q - p), that is one minus the closeness max(0, 1 - |p - q|) of Ben's evaluator (doc05 bundle ls_eval.py, tol_body); on Rational01 values it is |p - q|; (Pullback h T) gives T's distance of h(p), h(q); (Meet T1 .. Tn) gives the Max of the distances; Trivial gives 0; Discrete gives If (Eq p q) 0 1. So the sup over all real states is decided, never estimated from sampled states.

- Unsatisfiable: Conditional on dcalc-lra, as above. Satisfiable: Refuted with the pair (xh, x), their images and both distances, replayed by evaluation.

## What answers Unsupported (with the reason)

- A term outside the dcalc-lra fragment (a product of two variables, Int or Nat carriers, a carrier form other than All/Enum/Subset/Product/Reach), as in step 15.
- A distance other than OneMinusAbsoluteDifference, Pullback, Meet, Trivial and Discrete; a Grade whose L or eta is not a rational constant.
- A BlockPartition on a carrier that is not a Reach carrier, or not the machine's own States carrier; a machine whose actions differ from the reached machine's; Merge entries; a partition field other than On, Block, Successor and Invariant.
- In the bounded search, a parameter carrier with more than 64 values, or more than 50000 reached states (ours, below).

## The decision procedure

These two requests use dcalc-lra with a second elimination routine, fm2 in ops_stats.c. It is the same exact Fourier-Motzkin with three reductions that change the work and not the answer: equalities are solved and substituted, the cheapest variable is eliminated first, and of rows with equal coefficients only the tightest is kept. With step 15's routine, SafeFloor and the three CheckImplementation rows reached the row cap and answered Unknown. (ours: step 13 and step 15 requests keep the old routine, so their answers and witnesses stay byte-identical.) Every model is still replayed by substitution into the original formula. An Unsat answer is not proof-checked, hence Conditional.

The term reader also gains Switch (total and exclusive, as families.c reads it) and GetTuple with a literal index. Both apply to every request on the term reader.

## Rules that are ours

- Routing: only CheckBlockPartition and CheckImplementation are added to step 15's path, and only when the release answer is the Families refusal of For over a non-symbol carrier. Reason: every other row and both release outputs stay byte-identical.
- The invariant scope uses C, the reached machine's States carrier, with closure folded into the Step obligation. Reason: the documents state closure of I (W03 l.1260) and closure of C (G l.570) separately; I = C and J must be closed for the induction to be sound, and one query per action decides both.
- The order of obligations (Init, Step, Coverage, Disjointness, Constancy, Stability) and the report of the first failure. Reason: the documents fix no order; this is ops_sym.c's order.
- M and M0 must have the same action entries (else Unsupported). Reason: reachability is under M0's actions and Stability is about M's; one induction covers both only when they are the same.
- Only Reach carriers. Reason: on an ordinary carrier an Invariant would silently narrow the claim to the states that satisfy it.
- A search that exhausts the reachable set without a violation still answers Unknown, with `(Complete True)`. Reason: it is a statement about a search, not an induction; the weaker answer is safe.
- Unknown when induction fails and no reachable violation is found (W03 l.1448 gives this answer for the bit-vector engine; we use it for real states too). Reason: an undecided claim must not be Conditional or Refuted.
- Parameter values in the search: a For carrier on a rational type is enumerated by asking dcalc-lra for a member, excluding it, and asking again, at most 64 times; a carrier with more values is Unsupported. Reason: Bit is (Subset Rat bit), finite only through its predicate; the search must cover every value, so it may not guess them.
- The search caps (64 values, 50000 states). Reason: a work limit (W03 l.4464 "never a semantic horizon"); reaching one is Unsupported, never a weaker answer.
- The pair order (xh, x) = (GetTuple 0, GetTuple 1) for the Pairs map. Reason: W04 l.3746 names "ordered audit pairs (x-hat, x)" but no projection. The table engine does not evaluate Pairs at the start commit (ops_contracts.c refuses it), so there is nothing to agree with yet; a parallel task (mg 83-89) adds it there.
- The witness forms: `(Witness (Obligation ..) (Values ..))` as in step 15, and for a reachable violation `(Witness (Run (Path a1 .. an) (States s0 .. sn)) (Obligation ..))`. Reason: the documents give the answers' content (a state, a run, a difference) in prose, not a result form. Our witnesses need not be the documents' (W05 l.1874-1877, l.1883-1884); any one that replays is valid, and the replay checks it.

## Gates

`tests/dcalc/wx_lsmotiv/run_lsmotiv.py`: a canary of 20 requests with hand-derived answers under our own names (`fixtures/lm_canary.metta`); a release fixture; the five doc05 rows; a differential test of fm2 against step 15's routine; a check that the added code holds no document declaration name. Refuted runs and pairs are replayed by Ben's `ls_eval.py` (`replay.py`), which is not part of dcalc; for a run it also confirms by its own breadth-first search that no shorter violating run exists. A Refuted representative is replayed too: `ls_eval` evaluates the declared block body on the printed value and must answer False (`replay_rep`). `run_lsmotiv_mutants.py`: a control and 17 source mutants. Both are in dcalc-run-all.
