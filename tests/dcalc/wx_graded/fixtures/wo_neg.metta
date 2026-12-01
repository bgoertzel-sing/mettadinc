;; WX-GRADED negative: 64-bit overflow inside a nested NatArith Sub ((0 - 2) - 9223372036854775807) must not be answered.
(DC.Module WO1
  (Profile Graded)
  (Use NatArith)
  (Carrier Count (Of Nat) (Enum 0 1 2 3))
  (Carrier Flag (Of Symbol) (Enum yes no))
  (Map down (From Count) (To Count) (Cases ($n (Sub (Sub $n 2) 9223372036854775807))))
  (Map code (From Count) (To Flag) (Cases ($n (If (Eq $n 0) yes no))))
  (Machine M (States Count) (Action down down))
  (Representation R (Of M) (Encode code)))
!(dc.run WO1 (Defects R))
