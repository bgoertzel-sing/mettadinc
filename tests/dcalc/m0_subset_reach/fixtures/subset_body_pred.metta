;; WX-MAPCALL gates: a Subset carrier whose predicate is a Body map (ex3 FreeA/B/C form, skill_share.metta l.60-65).
;; Hand answers:
;;  SB   wall: p->True q->False r->False; free = (Body ($y) (Not (wall $y))) = {q,r}; enc q->k1 r->k2 injective -> Checked.
;;  SBC  control: same machine on all of A: enc p = enc r = k2, obs p = o1, obs r = o2 -> Refuted (a lowering that
;;       kept p in the Subset would answer Refuted for SB too).
;;  SBM  Body predicate calls a map through another map: free2 = (Not (wall (swap $y))), swap p<->q, r->r:
;;       wall(swap p)=wall q=False -> p kept; q: wall p=True -> dropped; r kept -> {p,r}; enc p->k1 r->k2 -> Checked.
;;  SBX  Body predicate uses an operator outside the fragment (Foo) -> not Checked; reason names the predicate.
(DC.Module SB
  (Profile Crisp)
  (Carrier A (Of Symbol) (Enum p q r))
  (Carrier K (Of Symbol) (Enum k1 k2))
  (Carrier O (Of Symbol) (Enum o1 o2))
  (Map wall (From A) (To Bool) (Cases (p True) (q False) (r False)))
  (Map free (From A) (To Bool) (Body ($y) (Not (wall $y))))
  (Carrier B (Of Symbol) (Subset A free))
  (Map enc (From A) (To K) (Cases (p k2) (q k1) (r k2)))
  (Map obs (From A) (To O) (Cases (p o1) (q o1) (r o2)))
  (Map stay (From A) (To A) (Cases ($a $a)))
  (Machine M (States B) (Observe obs obs) (Action stay stay))
  (Representation R (Of M) (Encode enc)))
!(dc.run SB (CheckNow R))
(DC.Module SBC
  (Profile Crisp)
  (Carrier A (Of Symbol) (Enum p q r))
  (Carrier K (Of Symbol) (Enum k1 k2))
  (Carrier O (Of Symbol) (Enum o1 o2))
  (Map enc (From A) (To K) (Cases (p k2) (q k1) (r k2)))
  (Map obs (From A) (To O) (Cases (p o1) (q o1) (r o2)))
  (Map stay (From A) (To A) (Cases ($a $a)))
  (Machine M (States A) (Observe obs obs) (Action stay stay))
  (Representation R (Of M) (Encode enc)))
!(dc.run SBC (CheckNow R))
(DC.Module SBM
  (Profile Crisp)
  (Carrier A (Of Symbol) (Enum p q r))
  (Carrier K (Of Symbol) (Enum k1 k2))
  (Carrier O (Of Symbol) (Enum o1 o2))
  (Map wall (From A) (To Bool) (Cases (p True) (q False) (r False)))
  (Map swap (From A) (To A) (Cases (p q) (q p) (r r)))
  (Map free2 (From A) (To Bool) (Body ($y) (Not (wall (swap $y)))))
  (Carrier B (Of Symbol) (Subset A free2))
  (Map enc (From A) (To K) (Cases (p k1) (q k1) (r k2)))
  (Map obs (From A) (To O) (Cases (p o1) (q o1) (r o2)))
  (Map stay (From A) (To A) (Cases ($a $a)))
  (Machine M (States B) (Observe obs obs) (Action stay stay))
  (Representation R (Of M) (Encode enc)))
!(dc.run SBM (CheckNow R))
(DC.Module SBX
  (Profile Crisp)
  (Carrier A (Of Symbol) (Enum p q r))
  (Carrier K (Of Symbol) (Enum k1 k2))
  (Carrier O (Of Symbol) (Enum o1 o2))
  (Map badp (From A) (To Bool) (Body ($y) (Foo $y)))
  (Carrier B (Of Symbol) (Subset A badp))
  (Map enc (From A) (To K) (Cases (p k1) (q k2) (r k2)))
  (Map obs (From A) (To O) (Cases (p o1) (q o2) (r o2)))
  (Map stay (From A) (To A) (Cases ($a $a)))
  (Machine M (States B) (Observe obs obs) (Action stay stay))
  (Representation R (Of M) (Encode enc)))
!(dc.run SBX (CheckNow R))
