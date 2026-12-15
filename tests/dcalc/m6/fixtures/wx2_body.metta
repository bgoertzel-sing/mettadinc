;; WX-TRANSFER-2 (t-2026-12-04-mettadinc-wx-transfer-2-v2): Body-map responses on Subset/Product carriers.
;; A 3x3 grid with a wall at the centre; FreeP = cells where (Body) free-p holds, a Subset whose predicate calls a
;; Cases map; Q is P seen in an up-down mirror.  Responses are Body maps over (Product FreeP Dir) or a declared
;; Product carrier; the mirror maps are Cases rows with patterns and Sub (NatArith).
(DC.Module Wx2Body
  (Profile Crisp)
  (Use Transfers Hives NatArith)
  (Carrier Coord (Of Nat) (Enum 0 1 2))
  (Carrier Grid (Of (Tuple Nat Nat)) (Product Coord Coord))
  (Carrier Dir (Of Symbol) (Enum up down))
  (Carrier Reward (Of Rational) (Enum 0 (Rat 1 2) 1))
  (Map wall (From Grid) (To Bool) (Cases ((Tuple $r $c) (And (Eq $r 1) (Eq $c 1)))))
  (Map free-p (From Grid) (To Bool) (Body ($y) (Not (wall $y))))
  (Carrier FreeP (Of (Tuple Nat Nat)) (Subset Grid free-p))
  (Carrier PD (Of (Tuple (Tuple Nat Nat) Symbol)) (Product FreeP Dir))
  (Map row (From Grid) (To Nat) (Cases ((Tuple $r $c) $r)))
  (Map flip-cell (From Grid) (To Grid) (Cases ((Tuple $r $c) (Tuple (Sub 2 $r) $c))))
  (Map flip-dir (From Dir) (To Dir) (Cases (up down) (down up)))
  (Map mirror-cell (From Grid) (To Grid) (Cases ((Tuple $r $c) (Tuple $r (Sub 2 $c)))))
  (Map same-cell (From Grid) (To Grid) (Cases ((Tuple $r $c) (Tuple $r $c))))
  (Map same-dir (From Dir) (To Dir) (Cases (up up) (down down)))
  ;; up off the top row earns 1, down off the bottom row 1/2, a blocked move 0 (not up-down symmetric)
  (Map respond-P (From (Product FreeP Dir)) (To Reward)
    (Body ($ym)
      (If (Eq (GetTuple $ym 1) up)
          (If (Lt 0 (row (GetTuple $ym 0))) 1 0)
          (If (Lt (row (GetTuple $ym 0)) 2) (Rat 1 2) 0))))
  (Map respond-Q (From PD) (To Reward)
    (Body ($ym) (respond-P (Tuple (flip-cell (GetTuple $ym 0)) (flip-dir (GetTuple $ym 1))))))
  (MethodSystem P (States FreeP) (Methods Dir) (Response respond-P))
  (MethodSystem Q (States FreeP) (Methods Dir) (Response respond-Q))
  (Transfer PQ (Source P) (Target Q) (StatePullback flip-cell) (MethodPushforward flip-dir))
  (Transfer PQnaive (Source P) (Target Q) (StatePullback same-cell) (MethodPushforward same-dir))
  (Symmetry FlipP (Of P) (States flip-cell) (Methods flip-dir))   ; not a symmetry of P
  (Symmetry MirP (Of P) (States mirror-cell) (Methods same-dir))
  (Symmetry IdP (Of P) (States same-cell) (Methods same-dir))
  (Transfer QP (Source Q) (Target P) (StatePullback flip-cell) (MethodPushforward flip-dir))
  (TransferHive PQHive (Member P) (Member Q) (Edge PQ) (Edge QP) (Cycle P Q) (Gauge P MirP IdP))
  (TransferHive PQHiveBad (Member P) (Member Q) (Edge PQ) (Edge QP) (Cycle P Q) (Gauge P MirP FlipP))
  ;; negatives
  (Map respond-short (From (Product FreeP)) (To Reward) (Body ($ym) 1))            ; Product missing the Methods factor
  (MethodSystem Short (States FreeP) (Methods Dir) (Response respond-short))
  (Transfer PShort (Source P) (Target Short) (StatePullback same-cell) (MethodPushforward same-dir))
  (Map respond-typed (From (Tuple (Tuple Nat Nat) Symbol)) (To Reward) (Body ($ym) 1))   ; a type-form From
  (MethodSystem Typed (States FreeP) (Methods Dir) (Response respond-typed))
  (Transfer PTyped (Source P) (Target Typed) (StatePullback same-cell) (MethodPushforward same-dir))
  (Map top (From Grid) (To Reward) (Cases ((Tuple 0 $c) 1)))                         ; no row for rows 1 and 2
  (Map respond-hole (From (Product FreeP Dir)) (To Reward) (Body ($ym) (top (GetTuple $ym 0))))
  (MethodSystem Hole (States FreeP) (Methods Dir) (Response respond-hole))
  (Transfer PHole (Source P) (Target Hole) (StatePullback same-cell) (MethodPushforward same-dir))
  (Map respond-xor (From (Product FreeP Dir)) (To Reward) (Body ($ym) (If (Xor True False) 1 0)))   ; an operator outside the fragment
  (MethodSystem XorS (States FreeP) (Methods Dir) (Response respond-xor))
  (Transfer PXor (Source P) (Target XorS) (StatePullback same-cell) (MethodPushforward same-dir)))

!(dc.run Wx2Body (CheckTransfer PQ))
!(dc.run Wx2Body (CheckTransfer PQnaive))
!(dc.run Wx2Body (CheckTransfer PQnaive (Metric ExpectedReward) (Within (Rat 1 2))))
!(dc.run Wx2Body (CheckValuePullback PQnaive))
!(dc.run Wx2Body (CheckTransferHive PQHive))
!(dc.run Wx2Body (CheckTransferHive PQHiveBad))
!(dc.run Wx2Body (CheckTransfer PShort))
!(dc.run Wx2Body (CheckTransfer PTyped))
!(dc.run Wx2Body (CheckTransfer PHole))
!(dc.run Wx2Body (CheckTransfer PXor))
