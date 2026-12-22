;; T-EX1-WEAKEST canary (hand-built, docs/WEAKEST_GREEDY_RADIUS.md).  The step is the identity, so the
;; behavioral distance is the observation distance |a - b|.
;; Line L: s0 = 1/10, s1 = 2/10, s2 = 0, s3 = 3/10.  Within 1/10 the admissible pairs are (s0 s1), (s0 s2),
;; (s1 s3).  Greedy merges the least tied pair (s0 s1) first and then nothing: {s0 s1} {s2} {s3},
;; weakness 6/16 = 3/8, Optimality Unknown.  Exhaustive finds {s0 s2} {s1 s3}, weakness 8/16 = 1/2.
;; Line P: p0 = 5/10, p1 = 1/10, p2 = 0, p3 = 6/10, p4 = 2/10, p5 = 7/10.  Within 1/10 the fewest centers
;; is 2 and the only optimal set is {p1 p3}; 1 center is refuted.  Partition {p0 p3 p5} {p1 p2 p4},
;; radius defect 1/10.  ColdCenters induces on those classes with representatives p1 and p3.
(DC.Module WeakestCanary
  (Profile Graded)
  (Carrier L (Of Symbol) (Enum s0 s1 s2 s3))
  (Carrier P (Of Symbol) (Enum p0 p1 p2 p3 p4 p5))
  (Map lobs (From L) (To Rational01) (Cases (s0 (Rat 1 10)) (s1 (Rat 2 10)) (s2 (Rat 0 1)) (s3 (Rat 3 10))))
  (Map lstep (From L) (To L) (Cases (s0 s0) (s1 s1) (s2 s2) (s3 s3)))
  (Map pobs (From P) (To Rational01) (Cases (p0 (Rat 5 10)) (p1 (Rat 1 10)) (p2 (Rat 0 1)) (p3 (Rat 6 10)) (p4 (Rat 2 10)) (p5 (Rat 7 10))))
  (Map pstep (From P) (To P) (Cases (p0 p0) (p1 p1) (p2 p2) (p3 p3) (p4 p4) (p5 p5)))
  (Tolerance Dist (On Rational01) (OneMinusAbsoluteDifference))
  (Machine LineL (States L) (Observe lobs lobs (Values Dist)) (Action lstep lstep))
  (Machine LineP (States P) (Observe pobs pobs (Values Dist)) (Action pstep pstep))
  (Measure UniL (On L) (Uniform))
  (Measure UniP (On P) (Uniform))
  (Derive GreedyL (WeakestWithin LineL (Within (Rat 1 10)) (Under UniL) (Search Greedy)))
  (Derive ExhaustL (WeakestWithin LineL (Within (Rat 1 10)) (Kind Behavioral) (Discount 1) (Under UniL) (Search Exhaustive)))
  (Derive CentersP (WeakestWithin LineP (Within (Rat 1 10)) (Kind Radius) (Under UniP) (Objective Codes) (Search Exhaustive)))
  (Derive ColdCenters (InduceApprox (Output CentersP Representation) (Representatives (Choose (Output CentersP Representatives)))))
  (Derive RadiusNoObj (WeakestWithin LineP (Within (Rat 1 10)) (Kind Radius) (Under UniP) (Search Exhaustive)))
  (Derive RadiusGreedy (WeakestWithin LineP (Within (Rat 1 10)) (Kind Radius) (Under UniP) (Objective Codes) (Search Greedy)))
  (Derive ChooseOther (InduceApprox (Output ExhaustL Representation) (Representatives (Choose (Output CentersP Representatives))))))
!(dc.run WeakestCanary GreedyL)
!(dc.run WeakestCanary ExhaustL)
!(dc.run WeakestCanary CentersP)
!(dc.run WeakestCanary ColdCenters)
!(dc.run WeakestCanary RadiusNoObj)
!(dc.run WeakestCanary RadiusGreedy)
!(dc.run WeakestCanary ChooseOther)
