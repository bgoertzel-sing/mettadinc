;; WX-SURVEY review 3, finding 1 canary (bv): identity map on a bv carrier, shaped like m0_body_maps BG1; survey only
(DC.Module BvId
  (Profile Crisp)
  (Use BitVectors)
  (Carrier R (Of (BitVector 2)) (All))
  (Map id (From R) (To R) (Body ($r) $r))
  (Machine M (States R) (Observe id id) (Action id id))
  (Representation Rid (Of M) (Encode id)))
!(dc.run BvId (CheckNow Rid))
!(dc.run BvId (CheckUpdates Rid))
