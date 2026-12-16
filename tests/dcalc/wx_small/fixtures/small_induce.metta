;; T-SMALL gate fixture (ours, t-2026-12-16-mettadinc-wx-small): (InduceApprox R) on a bare Representation name induces
;; on R's code-equality classes over the states of R's own machine; a name that is not a Representation is refused with
;; what it is; (InduceExact (Output D Representation)) is evaluated without (Use Hyperseed) beyond release, and an Output
;; from a Derive that is itself an induced machine (no Representation output) is refused.
;; Two machines on different carriers, so that inducing on the wrong machine's states is visible.
(DC.Module SmallInduce
  (Profile Graded)
  (Carrier S (Of Symbol) (Enum a b c d))
  (Carrier T (Of Symbol) (Enum p q r))
  (Carrier Code (Of Symbol) (Enum X Y))
  (Map enc  (From S) (To Code) (Table (a X) (b X) (c Y) (d Y)))
  (Map step (From S) (To S) (Table (a b) (b c) (c d) (d d)))
  (Map encN  (From T) (To Code) (Table (p X) (q X) (r Y)))
  (Map stepN (From T) (To T) (Table (p q) (q p) (r r)))
  (Machine M (States S) (Observe enc enc) (Action go step))
  (Machine N (States T) (Observe enc encN) (Action go stepN))
  (Representation R  (Of M) (Encode enc))
  (Representation RN (Of N) (Encode encN))
  (Measure U (On S) (Uniform))
  (Derive Rf  (Refine R (Preserve Encoding) (Until Stable) (Under U)))
  (Derive Ind (InduceExact (Output Rf Representation))))
!(dc.run SmallInduce (InduceApprox R))
!(dc.run SmallInduce (InduceApprox RN))
!(dc.run SmallInduce (InduceApprox M))
!(dc.run SmallInduce (InduceApprox Rf))
!(dc.run SmallInduce (InduceApprox enc))
!(dc.run SmallInduce (InduceApprox NoSuch))
!(dc.run SmallInduce (InduceApprox (Output Rf Representation)))
!(dc.run SmallInduce (InduceExact (Output Rf Representation)))
!(dc.run SmallInduce Ind)
!(dc.run SmallInduce (InduceExact (Output Ind Representation)))
!(dc.run SmallInduce (InduceApprox (Output Ind Representation)))
!(dc.run SmallInduce (InduceExact (Output NoSuch Representation)))
