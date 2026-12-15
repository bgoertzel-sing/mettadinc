;; WX-TRANSFER-2 review 5 (high): the Only-name duplicate check holds for every module in both modes, not only for modules
;; that use Contracts or Transfers.  UseDup is the reviewer's case: a plain Crisp module (no Use) imports S via Only,
;; declares its own Carrier S, and asks an unrelated valid CheckNow; it is InvalidInput in release and beyond mode (rev 5:
;; Checked in both).  UseDupMap redeclares an Only-imported Map the same way.  UseOk is the control: it imports a name it
;; does not declare (T) and answers Checked in both modes, so the check refuses only a real redeclaration.
(DC.Module CrispHome
  (Profile Crisp)
  (Carrier S (Of Symbol) (Enum A B C D))
  (Carrier T (Of Symbol) (Enum t0 t1))
  (Carrier Bit (Of Nat) (Enum 0 1))
  (Map obs (From S) (To Bit) (Cases (A 0) (B 0) (C 1) (D 1))))
(DC.Module UseOk
  (Profile Crisp)
  (Import CrispHome (Only T))
  (Carrier S (Of Symbol) (Enum A B C D))
  (Carrier Bit (Of Nat) (Enum 0 1))
  (Map obs (From S) (To Bit) (Cases (A 0) (B 0) (C 1) (D 1)))
  (Map step (From S) (To S) (Cases (A C) (B D) (C C) (D D)))
  (Machine M (States S) (Observe obs obs) (Action step step))
  (Representation R (Of M) (Encode obs)))
(DC.Module UseDup
  (Profile Crisp)
  (Import CrispHome (Only S))
  (Carrier S (Of Symbol) (Enum A B C D))
  (Carrier Bit (Of Nat) (Enum 0 1))
  (Map obs (From S) (To Bit) (Cases (A 0) (B 0) (C 1) (D 1)))
  (Map step (From S) (To S) (Cases (A C) (B D) (C C) (D D)))
  (Machine M (States S) (Observe obs obs) (Action step step))
  (Representation R (Of M) (Encode obs)))
(DC.Module UseDupMap
  (Profile Crisp)
  (Import CrispHome (Only obs))
  (Carrier S (Of Symbol) (Enum A B C D))
  (Carrier Bit (Of Nat) (Enum 0 1))
  (Map obs (From S) (To Bit) (Cases (A 0) (B 1) (C 1) (D 1)))
  (Map step (From S) (To S) (Cases (A C) (B D) (C C) (D D)))
  (Machine M (States S) (Observe obs obs) (Action step step))
  (Representation R (Of M) (Encode obs)))
!(dc.run UseOk (CheckNow R))
!(dc.run UseDup (CheckNow R))
!(dc.run UseDupMap (CheckNow R))
