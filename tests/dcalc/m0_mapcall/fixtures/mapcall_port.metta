;; WX-MAPCALL gates, port family: an Action port (step $s) over a parameterised Cases map with a Switch on $s.
;; Hand answers (CheckUpdates: enc must be a congruence for every action of the family):
;;  MF   nxt p->q q->r r->r; (step u) = nxt, (step v) = identity; enc p->k1 q,r->k2.
;;       u: q->r (k2), r->r (k2) agree; v trivially -> Checked.
;;  MFM  mutant: nxt q->p, so u sends q to k1 and r to k2 while enc q = enc r -> Refuted.
;;  MFX  port applies step to w, not in Pol -> not Checked.
(DC.Module MF
  (Profile Crisp)
  (Use Families)
  (Carrier A (Of Symbol) (Enum p q r))
  (Carrier K (Of Symbol) (Enum k1 k2))
  (Carrier Pol (Of Symbol) (Enum u v))
  (Map nxt (From A) (To A) (Table (p q) (q r) (r r)))
  (Map step (Parameters ($s Pol)) (From A) (To A) (Cases ($a (Switch $s (u (nxt $a)) (v $a)))))
  (Map enc (From A) (To K) (Cases (p k1) (q k2) (r k2)))
  (Machine M (States A) (Observe enc enc) (Action (step $s) (step $s) (For $s Pol)))
  (Representation R (Of M) (Encode enc)))
!(dc.run MF (CheckUpdates R))
(DC.Module MFM
  (Profile Crisp)
  (Use Families)
  (Carrier A (Of Symbol) (Enum p q r))
  (Carrier K (Of Symbol) (Enum k1 k2))
  (Carrier Pol (Of Symbol) (Enum u v))
  (Map nxt (From A) (To A) (Table (p q) (q p) (r r)))
  (Map step (Parameters ($s Pol)) (From A) (To A) (Cases ($a (Switch $s (u (nxt $a)) (v $a)))))
  (Map enc (From A) (To K) (Cases (p k1) (q k2) (r k2)))
  (Machine M (States A) (Observe enc enc) (Action (step $s) (step $s) (For $s Pol)))
  (Representation R (Of M) (Encode enc)))
!(dc.run MFM (CheckUpdates R))
(DC.Module MFX
  (Profile Crisp)
  (Use Families)
  (Carrier A (Of Symbol) (Enum p q r))
  (Carrier K (Of Symbol) (Enum k1 k2))
  (Carrier Pol (Of Symbol) (Enum u v))
  (Map nxt (From A) (To A) (Table (p q) (q r) (r r)))
  (Map step (Parameters ($s Pol)) (From A) (To A) (Cases ($a (Switch $s (u (nxt $a)) (v $a)))))
  (Map enc (From A) (To K) (Cases (p k1) (q k2) (r k2)))
  (Machine M (States A) (Observe enc enc) (Action (step w) (step w)))
  (Representation R (Of M) (Encode enc)))
!(dc.run MFX (CheckUpdates R))
