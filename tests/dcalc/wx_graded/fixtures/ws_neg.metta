;; WX-GRADED negative: Sub whose result leaves the declared carrier (0 - 1 = -1 not in Count) must not be answered.
(DC.Module WS1
  (Profile Graded)
  (Use NatArith)
  (Carrier Count (Of Nat) (Enum 0 1 2 3))
  (Carrier Flag (Of Symbol) (Enum yes no))
  (Map down (From Count) (To Count) (Cases ($n (Sub $n 1))))
  (Map code (From Count) (To Flag) (Cases ($n (If (Eq $n 0) yes no))))
  (Machine M (States Count) (Action down down))
  (Representation R (Of M) (Encode code)))
!(dc.run WS1 (Defects R))
