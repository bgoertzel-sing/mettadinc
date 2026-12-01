;; WX-SURVEY review 3, finding 1 canary (enum): identity map on a enum carrier, shaped like m0_body_maps BG1; survey only
(DC.Module EnId
  (Profile Crisp)
  
  (Carrier R (Of Int) (Enum 0 1 2 3))
  (Map id (From R) (To R) (Body ($r) $r))
  (Machine M (States R) (Observe id id) (Action id id))
  (Representation Rid (Of M) (Encode id)))
!(dc.run EnId (CheckNow Rid))
!(dc.run EnId (CheckUpdates Rid))
