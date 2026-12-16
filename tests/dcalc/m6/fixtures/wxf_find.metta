;; WX-FINDTRANSFERS (t-2026-12-16-mettadinc-wx-findtransfers): FindTransfers and TransportSkill on small tables.
;; S and T share states {p q r} and methods {x y}; T is S read through the 3-cycle cyc (p->q->r->p) on states and the
;; swap of x and y on methods, so (cyc swap) is the one exact transfer among the candidates below.  Back is the inverse
;; transfer T -> S, so the round trip S -> T -> S is the identity and returns every skill unchanged.  U has its own
;; state carrier {u v w}: a transport to U lists no Changed states (no comparison across carriers).
(DC.Module WxfFind
  (Profile Crisp)
  (Use Transfers)
  (Carrier St (Of Symbol) (Enum p q r))
  (Carrier Big (Of Symbol) (Enum p q r w))
  (Carrier Act (Of Symbol) (Enum x y))
  (Carrier Uv (Of Symbol) (Enum u v w))
  (Carrier Reward (Of Rational) (Enum 0 (Rat 1 2) 1))
  (Map cyc (From St) (To St) (Table (p q) (q r) (r p)))
  (Map cyc-inv (From St) (To St) (Table (p r) (q p) (r q)))
  (Map same-st (From St) (To St) (Table (p p) (q q) (r r)))
  (Map leak (From St) (To Big) (Table (p q) (q r) (r w)))          ; r has no source state
  (Map swap (From Act) (To Act) (Table (x y) (y x)))
  (Map same-act (From Act) (To Act) (Table (x x) (y y)))
  (Map lab (From Uv) (To St) (Table (u p) (v q) (w r)))
  (Map rS (From (Product St Act)) (To Reward)
    (Table ((Tuple p x) 1) ((Tuple p y) 0) ((Tuple q x) 0) ((Tuple q y) (Rat 1 2)) ((Tuple r x) (Rat 1 2)) ((Tuple r y) 0)))
  (Map rT (From (Product St Act)) (To Reward)    ; rT(b, m) = rS(cyc b, swap m)
    (Table ((Tuple p x) (Rat 1 2)) ((Tuple p y) 0) ((Tuple q x) 0) ((Tuple q y) (Rat 1 2)) ((Tuple r x) 0) ((Tuple r y) 1)))
  (Map rU (From (Product Uv Act)) (To Reward)    ; rU(b, m) = rS(lab b, m)
    (Table ((Tuple u x) 1) ((Tuple u y) 0) ((Tuple v x) 0) ((Tuple v y) (Rat 1 2)) ((Tuple w x) (Rat 1 2)) ((Tuple w y) 0)))
  (MethodSystem S (States St) (Methods Act) (Response rS))
  (MethodSystem T (States St) (Methods Act) (Response rT))
  (MethodSystem U (States Uv) (Methods Act) (Response rU))
  (Transfer Good (Source S) (Target T) (StatePullback cyc) (MethodPushforward swap))
  (Transfer NoSquare (Source S) (Target T) (StatePullback cyc) (MethodPushforward same-act))   ; does not commute
  (Transfer Back (Source T) (Target S) (StatePullback cyc-inv) (MethodPushforward swap))
  (Transfer ToU (Source S) (Target U) (StatePullback lab) (MethodPushforward same-act))
  (Derive GoodChecked (CheckTransfer Good))
  (Derive NoSquareChecked (CheckTransfer NoSquare))
  (Derive NoSquareWithin (CheckTransfer NoSquare (Metric ExpectedReward) (Within 1)))   ; Checked, defect 1
  (Derive BackChecked (CheckTransfer Back))
  (Derive Round (ComposeTransfers (Output GoodChecked Transfer) (Output BackChecked Transfer)))
  (Map sk (From St) (To Act) (Table (p x) (q y) (r x)))
  (Map sk-u (From Uv) (To Act) (Table (u x) (v y) (w x)))     ; a skill of U, no value at S's states
  (Derive Found (FindTransfers S T (Candidates (same-st same-act) (cyc same-act) (cyc swap) (cyc-inv swap) (leak swap))))
  (Derive FoundNone (FindTransfers S T (Candidates (same-st same-act) (cyc same-act))))
  (Derive FoundWithin (FindTransfers S T (Candidates (cyc same-act) (cyc swap)) (Metric ExpectedReward) (Within 1)))
  (Derive Moved (TransportSkill Good sk))
  (Derive MovedOutput (TransportSkill (Output GoodChecked Transfer) sk))
  (Derive MovedRound (TransportSkill (Output Round Transfer) sk))
  (Derive MovedToU (TransportSkill ToU sk)))
;; positives: Found = 1 of 5 (cyc swap); FoundNone = Checked with Count 0 (an empty search is not a refutation);
;; FoundWithin = both ((cyc same-act) has ExpectedReward defect 1, within 1); Moved/MovedOutput: p x, q y, r y, changed at r;
;; MovedRound: unchanged (Count 0); MovedToU: u x, v y, w x, no Changed
!(dc.run WxfFind Found)
!(dc.run WxfFind FoundNone)
!(dc.run WxfFind FoundWithin)
!(dc.run WxfFind Moved)
!(dc.run WxfFind MovedOutput)
!(dc.run WxfFind MovedRound)
!(dc.run WxfFind MovedToU)
;; negatives: a non-commuting transfer, a Refuted premise, a skill with no value at a pulled-back state (sk-u), a candidate
;; that is not a pair of Maps (InvalidInput); a premise Checked only within a nonzero defect (Unsupported: the certified equality needs an exact transfer)
!(dc.run WxfFind (TransportSkill NoSquare sk))
!(dc.run WxfFind (TransportSkill (Output NoSquareChecked Transfer) sk))
!(dc.run WxfFind (TransportSkill Good sk-u))
!(dc.run WxfFind (FindTransfers S T (Candidates (cyc))))
!(dc.run WxfFind (TransportSkill (Output NoSquareWithin Transfer) sk))
