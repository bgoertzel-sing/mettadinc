;; T-TABLE-SYMREQ gates, evaluated path: machines the table engine does not tabulate (Body maps with If), states read
;; as the exact reachable set of a (Reach M (From e)) carrier.  Known answers (by hand):
;;   Live = {0 2 4 6} (inc adds 2 below 6, else 0).  Whole of Step2QLive (no observation): Checked, 4 states.
;;   Whole of Step2Live: Refuted Constancy at 4 (big is False at the representative 0, True at 4).
;;   Halves of Step2Live: Refuted Stability at 2 (inc takes 2, in Small, to 4, outside Small; 0 -> 2 stays in Small).
;;   Odometer: the reachable set of OdoLive has 65536 states: Unsupported (exceeds 4096, never truncated);
;;   a partition On Q (a 65536-element Product the table engine refuses): Unsupported naming the carrier.
(DC.Module ReachPart
  (Profile Crisp)
  (Use NatArith Families)
  (Carrier N (Of Nat) (Enum 0 1 2 3 4 5 6 7))
  (Const z N 0)
  (Map inc (From N) (To N) (Body ($x) (If (Lt $x 6) (Add $x 2) 0)))
  (Map big (From N) (To Bool) (Body ($x) (If (Le 4 $x) True False)))
  (Machine Step2 (States N) (Observe big big) (Action inc inc))
  (Machine Step2Q (States N) (Action inc inc))
  (Carrier Live (Of Nat) (Reach Step2 (From z)))
  (Machine Step2Live (States Live) (Like Step2))
  (Machine Step2QLive (States Live) (Like Step2Q))
  (BlockPartition Whole (On Live)
    (Block All (Body ($x) (Le 0 $x)) z) (Successor Any All All))
  (BlockPartition Halves (On Live)
    (Block Small (Body ($x) (Lt $x 4)) z) (Block Big (Body ($x) (Le 4 $x)) 4)
    (Successor Any Small Small) (Successor Any Big Big))
  (Carrier D (Of Nat) (Enum 0 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15))
  (Carrier Q (Of (Tuple Nat Nat Nat Nat)) (Product D D D D))
  (Const q0 Q (Tuple 0 0 0 0))
  (Map tick (From (Tuple Nat Nat Nat Nat)) (To (Tuple Nat Nat Nat Nat))
    (Cases ((Tuple $a $b $c $d)
      (If (Lt $a 15) (Tuple (Add $a 1) $b $c $d)
        (If (Lt $b 15) (Tuple 0 (Add $b 1) $c $d)
          (If (Lt $c 15) (Tuple 0 0 (Add $c 1) $d) (Tuple 0 0 0 (Min 15 (Add $d 1)))))))))
  (Machine Odo (States Q) (Action tick tick))
  (Carrier OdoLive (Of (Tuple Nat Nat Nat Nat)) (Reach Odo (From q0)))
  (Machine OdoW (States OdoLive) (Like Odo))
  (BlockPartition OdoAll (On OdoLive) (Block All (Body ($x) (Eq $x $x)) q0) (Successor Any All All))
  (BlockPartition QAll (On Q) (Block All (Body ($x) (Eq $x $x)) q0) (Successor Any All All)))
!(dc.run ReachPart (CheckBlockPartition Whole (Of Step2QLive)))
!(dc.run ReachPart (CheckBlockPartition Whole (Of Step2Live)))
!(dc.run ReachPart (CheckBlockPartition Halves (Of Step2Live)))
!(dc.run ReachPart (CheckBlockPartition OdoAll (Of OdoW)))
!(dc.run ReachPart (CheckBlockPartition QAll (Of Odo)))
