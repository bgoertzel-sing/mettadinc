# Step 21 Do 1: the obligations of ls 26-30 (posted as hive progress 16:26, record position 13074)

Carrier X = Motive (bundle l.375-376): gi in [1/4,1]; g1, a, c in [0,1]; nu, rho in {0,1}. Actions: cycle, and stimulus(n,r) for n, r in Bit = {0,1}. Every map is piecewise linear: If/Switch on linear comparisons, Max/Min/clip, Add/Sub, Div by the constant 2. No product of two variables appears, so ALL obligations below are linear and dcalc-lra (step 15) decides them.

## ls 26 / 27 CheckBlockPartition (W05 l.1869-1879)

Invariant J(x) = 1/2 <= gi (safe-region); block Safe = not (gi < 1/2).
- (I) J(start): ground, start has gi = 3/4.
- (S) for each action a, x in X with J(x): T_a(x) in X and J(T_a(x)). One LRA query per action family (If branches split).
- (B) x in X with J(x) -> Safe(x); (Successor Any Safe Safe) follows from (S) because J = Safe. Constancy of `below` on Safe: below is False on Safe.
- Expected: SafeFloor all unsatisfiable -> Conditional. SafePlain: (S, cycle) has a model, e.g. doc05's (1/2, 3/4, 0, 0, 1, 0) -> gi 1/4. A counterexample to induction does not refute; then the bounded search over reachable states from start within Unrollings 8 (5 action instances, deterministic, exact rationals, deduplicated, exhaustive to the bound). A reachable state with gi < 1/2 -> Refuted with that run. doc05's run: stimulus(1,0) then 4 cycles, gi 3/4, 3/4, 3/4, 1/2, 1/4.

## ls 28 / 29 / 30 CheckImplementation (W05 l.1880-1887)

Pairs same-state: audited pairs are (x, x), input distance 0. Output distance d(x) = max(|gi(cf x) - gi(sf x)|, |g1(cf x) - g1(sf x)|), cf = cycle-floor, sf = swapped-floor. Claim: for all x in Audit, d(x) <= 1*0 + eta. Negation: exists x with d(x) > eta (strict), linear after splitting Max/abs and the branches. Audit Settled adds a = (nu+g1)/2 and c = (rho+gi)/2 (linear equalities).
- Expected: eta = 9/10 unsatisfiable -> Conditional (sup 9/10 attained at (1, 2/5, 1, 0, 0, 1), so <= vs < matters). eta = 4/5 -> Refuted (doc05's witness difference 107/130; ours may differ, any model with d > 4/5 is valid). Settled, eta = 0 -> Conditional.
