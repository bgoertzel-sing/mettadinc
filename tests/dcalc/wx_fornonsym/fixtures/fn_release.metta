;; t-2026-12-19-mettadinc-wx-for-nonsym: a module the first release admits up to the For refusal, so that
;; release mode reaches the Families (For $v C) refusal; it must stay that refusal in release mode
(DC.Module FnRel
  (Profile (Dynamics Deterministic) (Values Crisp) (Carriers Symbolic))
  (Use Families)
  (Carrier N (Of Int) (All))
  (Carrier Sw (Of Bool) (Enum False True))
  (Map add (Parameters ($k N)) (From Bool) (To Bool) (Body ($s) $s))
  (Map id (From Bool) (To Bool) (Body ($s) $s))
  (Machine M (States Sw) (Observe id id) (Action (add $k) (add $k) (For $k N)))
  (Representation R (Of M) (Encode id)))
!(dc.run FnRel (CheckNow R))
!(dc.run FnRel (CheckUpdates R))
