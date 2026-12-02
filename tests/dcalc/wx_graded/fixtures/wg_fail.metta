;; WX-GRADED v2 review 1 F2: the ordered NatArith failure value (Failed NonPositiveDivisor) under Profile Graded.
;; GFP: positive control, (Quot x 2) on {5} = 2 in a Graded module: Checked.
(DC.Module GFP
  (Profile Graded)
  (Use NatArith)
  (Carrier A0 (Of Int) (Enum 5))
  (Carrier A1 (Of Int) (Enum 2))
  (Map m0 (From A0) (To A1) (Body ($x) (Quot $x 2)))
  (Map id (From A0) (To A0) (Body ($x) $x))
  (Machine M (States A0) (Observe o m0) (Action a id))
  (Representation R (Of M) (Encode m0)))
!(dc.run GFP (CheckNow R))
;; GZQ: (Quot 5 0) = (Failed NonPositiveDivisor) under Graded
(DC.Module GZQ
  (Profile Graded)
  (Use NatArith)
  (Carrier A0 (Of Int) (Enum 5))
  (Map m0 (From A0) (To A0) (Body ($x) (Quot $x 0)))
  (Map id (From A0) (To A0) (Body ($x) $x))
  (Machine M (States A0) (Observe o m0) (Action a id))
  (Representation R (Of M) (Encode m0)))
!(dc.run GZQ (CheckNow R))
;; GZR: (Rem 5 0) = (Failed NonPositiveDivisor) under Graded
(DC.Module GZR
  (Profile Graded)
  (Use NatArith)
  (Carrier A0 (Of Int) (Enum 5))
  (Map m0 (From A0) (To A0) (Body ($x) (Rem $x 0)))
  (Map id (From A0) (To A0) (Body ($x) $x))
  (Machine M (States A0) (Observe o m0) (Action a id))
  (Representation R (Of M) (Encode m0)))
!(dc.run GZR (CheckNow R))
;; GNQ: (Quot 5 -2) = (Failed NonPositiveDivisor) under Graded
(DC.Module GNQ
  (Profile Graded)
  (Use NatArith)
  (Carrier A0 (Of Int) (Enum 5))
  (Map m0 (From A0) (To A0) (Body ($x) (Quot $x -2)))
  (Map id (From A0) (To A0) (Body ($x) $x))
  (Machine M (States A0) (Observe o m0) (Action a id))
  (Representation R (Of M) (Encode m0)))
!(dc.run GNQ (CheckNow R))
