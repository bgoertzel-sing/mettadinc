"""Writes codes_canary.metta (python3 gen_canary.py > codes_canary.metta)."""
def table(states, near):
    ok = {frozenset(p.split()) for p in near}; out = []
    for i, x in enumerate(states):
        for y in states[i + 1:]:
            out.append('(%s %s (Rat %s))' % (x, y, '9 10' if frozenset((x, y)) in ok else '0 1'))
    return '(SymmetricTable (Diagonal 1) %s)' % ' '.join(out)
def ident(n, c, st): return '  (Map %s (From %s) (To %s) (Cases %s))' % (n, c, c, ' '.join('(%s %s)' % (s, s) for s in st))
K = list('abcdwxyz'); C5 = ['c%d' % i for i in range(5)]
print(''';; T-EX1-FEWEST canary (hand-built, docs/WEAKEST_CODES.md; written by gen_canary.py).  Within 1/10 unless noted.
;; Star: a b c d are pairwise 1/10 apart, and so are a-w, b-x, c-y, d-z; every other pair is 1 apart.  Fewest codes:
;;   {a w}{b x}{c y}{d z}, 4 codes, weakness 16/64, clique w x y z.  Largest weakness (the default objective):
;;   {a b c d}{w}{x}{y}{z}, 5 classes, weakness 20/64.  The two objectives disagree.
;; Ring: c0..c4 in a ring, neighbours 1/10 apart, others 1.  3 codes, largest clique 2: needs a refutation of 2 codes.
;; Fade: t0 -> u0, t1 -> u1, u0 and u1 stay; reports 0 0 0 1/5.  Discount 1: 3 codes.  Discount 1/2: 2 codes.
;; Grid: pairs over 0..3, reports r(p), r(n) with r = 0, 2/3, 1/3, 1; within 1/3.  Unrestricted 4 codes
;;   ({0 2}{1 3} on each count); tied intervals 9 codes ([0][1 2][3]); grids r to 1..3, r to 2..3: 6 codes at (1, 2).
(DC.Module CodesCanary
  (Profile Graded)
  (Carrier K (Of Symbol) (Enum a b c d w x y z))
  (Carrier R (Of Symbol) (Enum c0 c1 c2 c3 c4))
  (Carrier F (Of Symbol) (Enum t0 t1 u0 u1))
  (Carrier Q (Of Nat) (Enum 0 1 2 3))
  (Carrier QQ (Of (Tuple Nat Nat)) (Product Q Q))''')
print(ident('kid', 'K', K)); print(ident('rid', 'R', C5))
print('''  (Map fstep (From F) (To F) (Cases (t0 u0) (t1 u1) (u0 u0) (u1 u1)))
  (Map fobs (From F) (To Rational01) (Cases (t0 (Rat 0 1)) (t1 (Rat 0 1)) (u0 (Rat 0 1)) (u1 (Rat 1 5))))''')
r = ['(Rat 0 1)', '(Rat 2 3)', '(Rat 1 3)', '(Rat 1 1)']
print('  (Map rp (From QQ) (To Rational01) (Cases %s))' % ' '.join('((Tuple %d %d) %s)' % (p, n, r[p]) for p in range(4) for n in range(4)))
print('  (Map rn (From QQ) (To Rational01) (Cases %s))' % ' '.join('((Tuple %d %d) %s)' % (p, n, r[n]) for p in range(4) for n in range(4)))
print('  (Map qid (From QQ) (To QQ) (Cases ((Tuple $p $n) (Tuple $p $n))))')
print('  (Tolerance KT (On K) %s)' % table(K, ['a b', 'a c', 'a d', 'b c', 'b d', 'c d', 'a w', 'b x', 'c y', 'd z']))
print('  (Tolerance RT (On R) %s)' % table(C5, ['c0 c1', 'c1 c2', 'c2 c3', 'c3 c4', 'c0 c4']))
print('''  (Tolerance Dist (On Rational01) (OneMinusAbsoluteDifference))
  (Machine Star (States K) (Observe see kid (Values KT)) (Action stay kid))
  (Machine Ring (States R) (Observe see rid (Values RT)) (Action stay rid))
  (Machine Fade (States F) (Observe see fobs (Values Dist)) (Action step fstep))
  (Machine Grid (States QQ) (Observe p rp (Values Dist)) (Observe n rn (Values Dist)) (Action stay qid))
  (Measure UK (On K) (Uniform)) (Measure UR (On R) (Uniform)) (Measure UF (On F) (Uniform)) (Measure UQ (On QQ) (Uniform))
  (EncodingFamily Tied (Of Grid) (Generator (IntervalProduct Q Q (Tied True))))
  (EncodingFamily Untied (Of Grid) (Generator (IntervalProduct Q Q (Tied False))))
  (EncodingFamily Grids (Of Grid) (Generator (RoundedGrid (rp 1 3) (rn 2 3))))
  (EncodingFamily Coarse (Of Grid) (Generator (RoundedGrid (rp 1 1) (rn 1 1))))''')
T = '(Within (Rat 1 10))'; U = '(Within (Rat 1 3))'; C = '(Objective Codes)'; X = '(Search Exhaustive)'
D = [('StarCodes', 'WeakestWithin Star %s (Under UK) %s %s' % (T, C, X)),
     ('StarDefault', 'WeakestWithin Star %s (Kind Behavioral) (Under UK) %s' % (T, X)),
     ('StarWeakness', 'WeakestWithin Star %s (Under UK) (Objective Weakness) %s' % (T, X)),
     ('StarCold', 'InduceApprox (Output StarCodes Representation)'),
     ('RingCodes', 'WeakestWithin Ring %s (Kind Behavioral) (Under UR) %s %s' % (T, C, X)),
     ('FadeCodes', 'WeakestWithin Fade %s (Under UF) %s %s' % (T, C, X)),
     ('FadeHalf', 'WeakestWithin Fade %s (Discount (Rat 1 2)) (Under UF) %s %s' % (T, C, X)),
     ('GridCodes', 'WeakestWithin Grid %s (Under UQ) %s %s' % (U, C, X))]
D += [(n, 'WeakestWithin Grid %s (Under UQ) %s (Family %s) %s' % (U, C, f, X)) for n, f in
      (('GridTied', 'Tied'), ('GridRound', 'Grids'), ('GridUntied', 'Untied'))]
D += [('GridEmpty', 'WeakestWithin Grid (Within (Rat 1 100)) (Under UQ) %s (Family Coarse) %s' % (C, X)),
      ('FamilyDefault', 'WeakestWithin Grid %s (Under UQ) (Family Tied) %s' % (U, X)),
      ('FamilyOther', 'WeakestWithin Star %s (Under UK) %s (Family Tied) %s' % (T, C, X)),
      ('CodesGreedy', 'WeakestWithin Star %s (Under UK) %s (Search Greedy)' % (T, C))]
for i, (n, q) in enumerate(D): print('  (Derive %s (%s))%s' % (n, q, ')' if i == len(D) - 1 else ''))
for n, _ in D: print('!(dc.run CodesCanary %s)' % n)
