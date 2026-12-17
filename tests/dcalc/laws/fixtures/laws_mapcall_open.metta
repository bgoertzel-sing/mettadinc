;; WX-LAWMAP (t-2026-12-17-mettadinc-wx-dproc-lawmap): map calls / Switch in a law term that do not close are refused
;; with a precise reason (beyond release), never a value.  Each module names the expected reason in its comment.
;; Olawarg: the argument of pr is a law, not a closed value
(DC.Module Olawarg
  (Profile Stochastic)
  (Use Decisions)
  (Use Laws)
  (Carrier S (Of Symbol) (Enum A))
  (Carrier Act (Of Symbol) (Enum K))
  (Carrier Bit (Of Nat) (Enum 0 1))
  (Map pr (From S) (To Bit) (Cases (A 0)))
  (Map rl (From (Product S Act)) (To (Law Bit)) (Cases ((Tuple A K) (Point (pr (Coin (Rat 1 2)))))))
  (Measure Pa (On S) (Masses (A 1)))
  (DecisionModel M (States S) (Actions Act) (RewardLaw rl) (Prior Pa)))
!(dc.run Olawarg (AverageModel M (Under Pa)))

;; Ofrom: the argument 0 is outside the From of pr
(DC.Module Ofrom
  (Profile Stochastic)
  (Use Decisions)
  (Use Laws)
  (Carrier S (Of Symbol) (Enum A))
  (Carrier Act (Of Symbol) (Enum K))
  (Carrier Bit (Of Nat) (Enum 0 1))
  (Map pr (From S) (To Bit) (Cases (A 0)))
  (Map rl (From (Product S Act)) (To (Law Bit)) (Cases ((Tuple A K) (Point (pr 0)))))
  (Measure Pa (On S) (Masses (A 1)))
  (DecisionModel M (States S) (Actions Act) (RewardLaw rl) (Prior Pa)))
!(dc.run Ofrom (AverageModel M (Under Pa)))

;; Ofree: the argument of pr is a free variable
(DC.Module Ofree
  (Profile Stochastic)
  (Use Decisions)
  (Use Laws)
  (Carrier S (Of Symbol) (Enum A))
  (Carrier Act (Of Symbol) (Enum K))
  (Carrier Bit (Of Nat) (Enum 0 1))
  (Map pr (From S) (To Bit) (Cases (A 0)))
  (Map rl (From (Product S Act)) (To (Law Bit)) (Cases ((Tuple A K) (Coin (pr $z)))))
  (Measure Pa (On S) (Masses (A 1)))
  (DecisionModel M (States S) (Actions Act) (RewardLaw rl) (Prior Pa)))
!(dc.run Ofree (AverageModel M (Under Pa)))

;; Oswarm: a Switch with no arm for 1 and no Any arm
(DC.Module Oswarm
  (Profile Stochastic)
  (Use Decisions)
  (Use Laws)
  (Use Families)
  (Carrier S (Of Symbol) (Enum A))
  (Carrier Act (Of Symbol) (Enum K))
  (Carrier Bit (Of Nat) (Enum 0 1))
  (Map pr (From S) (To Bit) (Cases (A 0)))
  (Map rl (From (Product S Act)) (To (Law Bit)) (Cases ((Tuple A K) (Image $b (Switch $b (0 1)) (Coin (Rat 1 2))))))
  (Measure Pa (On S) (Masses (A 1)))
  (DecisionModel M (States S) (Actions Act) (RewardLaw rl) (Prior Pa)))
!(dc.run Oswarm (AverageModel M (Under Pa)))

;; Orec: a recursive map is refused at admission (map-call cycle), before any law is evaluated
(DC.Module Orec
  (Profile Stochastic)
  (Use Decisions)
  (Use Laws)
  (Carrier S (Of Symbol) (Enum A))
  (Carrier Act (Of Symbol) (Enum K))
  (Carrier Bit (Of Nat) (Enum 0 1))
  (Map pr (From S) (To Bit) (Cases (A 0)))
  (Map lp (From Bit) (To Bit) (Body ($x) (lp $x)))
  (Map rl (From (Product S Act)) (To (Law Bit)) (Cases ((Tuple A K) (Image $b (lp $b) (Coin (Rat 1 2))))))
  (Measure Pa (On S) (Masses (A 1)))
  (DecisionModel M (States S) (Actions Act) (RewardLaw rl) (Prior Pa)))
!(dc.run Orec (AverageModel M (Under Pa)))

