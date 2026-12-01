;; WX-GRADED: a Graded module without NatArith whose map has a type-form To and crisp If/Eq conditions.
;; Release must keep refusing it (type-form maps are Crisp-only there); beyond-release admits it.
(DC.Module WGR1
  (Profile Graded)
  (Carrier Bit  (Of Symbol) (Enum lo hi))
  (Carrier Pair (Of (Tuple Symbol Symbol)) (Product Bit Bit))
  (Map same (From Pair) (To (Tuple Bool Bool))
    (Cases ((Tuple $a $b) (Tuple (Eq $a $b) (If (Eq $a hi) True False)))))
  (Map flip (From Pair) (To Pair)
    (Cases ((Tuple $a $b) (Tuple $b $a))))
  (Tolerance Sharp (On Bit) (Discrete))
  (Machine M (States Pair)
    (Action swap flip))
  (Representation Same (Of M) (Encode same)))
!(dc.run WGR1 (Defects Same))
!(dc.run WGR1 (CheckBehavioral Same (Horizon (Steps 0))))
