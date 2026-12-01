;; WX-GRADED: logic-free Graded Body maps WITHOUT NatArith. Release must keep refusing them (the Graded
;; Body branch is beyond-release only); beyond-release must answer WBQ1 exactly like the literal twin WBQ1C.
(DC.Module WBQ1
  (Profile Graded)
  (Carrier S (Of Symbol) (Enum a b c))
  (Carrier Flag (Of Symbol) (Enum yes no))
  (Map step (From S) (To S) (Cases (a b) (b c) (c a)))
  (Map obs (From S) (To Flag) (Cases (a yes) (b yes) (c no)))
  (Map code (From S) (To S) (Body ($s) $s))
  (Tolerance Sharp (On Flag) (Discrete))
  (Machine M (States S) (Observe obs obs (Values Sharp)) (Action step step))
  (Representation R (Of M) (Encode code)))
!(dc.run WBQ1 (Defects R))
(DC.Module WBQ1C
  (Profile Graded)
  (Carrier S (Of Symbol) (Enum a b c))
  (Carrier Flag (Of Symbol) (Enum yes no))
  (Map step (From S) (To S) (Cases (a b) (b c) (c a)))
  (Map obs (From S) (To Flag) (Cases (a yes) (b yes) (c no)))
  (Map code (From S) (To S) (Cases (a a) (b b) (c c)))
  (Tolerance Sharp (On Flag) (Discrete))
  (Machine M (States S) (Observe obs obs (Values Sharp)) (Action step step))
  (Representation R (Of M) (Encode code)))
!(dc.run WBQ1C (Defects R))
