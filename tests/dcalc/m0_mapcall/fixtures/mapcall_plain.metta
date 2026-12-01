;; WX-MAPCALL gates, plain form: a Cases body calls a declared Table map (F a).
;; Hand answers:
;;  MP   tag p->k1 q->k2 r->k2; enc = (Cases ($a (tag $a))); obs p->o1 q->o2 r->o2; enc-equal q,r agree on obs -> Checked.
;;  MPM  mutant: tag r->k1, so enc p = enc r = k1 but obs p=o1, obs r=o2 -> Refuted (a lowering that ignored tag would not see it).
;;  MPX  enc calls an undeclared map nosuch -> not Checked; reason names nosuch.
(DC.Module MP
  (Profile Crisp)
  (Carrier A (Of Symbol) (Enum p q r))
  (Carrier K (Of Symbol) (Enum k1 k2))
  (Carrier O (Of Symbol) (Enum o1 o2))
  (Map tag (From A) (To K) (Table (p k1) (q k2) (r k2)))
  (Map enc (From A) (To K) (Cases ($a (tag $a))))
  (Map obs (From A) (To O) (Cases (p o1) (q o2) (r o2)))
  (Map stay (From A) (To A) (Cases ($a $a)))
  (Machine M (States A) (Observe obs obs) (Action stay stay))
  (Representation R (Of M) (Encode enc)))
!(dc.run MP (CheckNow R))
(DC.Module MPM
  (Profile Crisp)
  (Carrier A (Of Symbol) (Enum p q r))
  (Carrier K (Of Symbol) (Enum k1 k2))
  (Carrier O (Of Symbol) (Enum o1 o2))
  (Map tag (From A) (To K) (Table (p k1) (q k2) (r k1)))
  (Map enc (From A) (To K) (Cases ($a (tag $a))))
  (Map obs (From A) (To O) (Cases (p o1) (q o2) (r o2)))
  (Map stay (From A) (To A) (Cases ($a $a)))
  (Machine M (States A) (Observe obs obs) (Action stay stay))
  (Representation R (Of M) (Encode enc)))
!(dc.run MPM (CheckNow R))
(DC.Module MPX
  (Profile Crisp)
  (Carrier A (Of Symbol) (Enum p q r))
  (Carrier K (Of Symbol) (Enum k1 k2))
  (Carrier O (Of Symbol) (Enum o1 o2))
  (Map enc (From A) (To K) (Cases ($a (nosuch $a))))
  (Map obs (From A) (To O) (Cases (p o1) (q o2) (r o2)))
  (Map stay (From A) (To A) (Cases ($a $a)))
  (Machine M (States A) (Observe obs obs) (Action stay stay))
  (Representation R (Of M) (Encode enc)))
!(dc.run MPX (CheckNow R))
