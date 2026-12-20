;; T-MG-LOWERING release guard: no library, so release 1 admits the module; each form L1-L3 must stay refused in release.
(DC.Module MgRelease
  (Profile Crisp)
  (Carrier St  (Of Symbol) (Enum open closed))
  (Carrier Who (Of Symbol) (Enum ben andy))
  (Carrier Rec (Of (Tuple Symbol Symbol)) (Product St Who))
  (Map close (From Rec) (To Rec) (Cases ((Tuple $s $w) (Tuple closed $w))))
  (Map isopen (From Rec) (To Bool) (Cases ((Tuple $s $w) (Eq $s open))))
  (Map isben  (From Rec) (To Bool) (Cases ((Tuple $s $w) (Eq $w ben))))
  (Map both (From Rec) (To Bool) (Body ($x) (And (isopen $x) (isben $x))))      ; L1 And
  (Map anti (From Rec) (To Bool) (Body ($x) (Not (isopen $x))))                 ; L1 Not
  (Map st-of (From Rec) (To Symbol) (Cases ((Tuple $s $w) $s)))                  ; L3 base-type To
  (Machine Open (States Rec) (Observe o isopen) (Action close close))
  (Machine Both (States Rec) (Observe b both) (Action close close))
  (Machine Anti (States Rec) (Observe a anti) (Action close close))
  (Representation OpenAsOpen (Of Open) (Encode isopen))   ; L2 Bool Encode
  (Representation AntiAsOpen (Of Open) (Encode anti))     ; L1+L2
  (Representation StAsOpen   (Of Open) (Encode st-of))    ; L3
  (Derive OpenMemory (MinimizeForQueries Open))
  (Derive BothMemory (MinimizeForQueries Both))
  (Derive AntiMemory (MinimizeForQueries Anti))
)
!(dc.run MgRelease OpenMemory)
!(dc.run MgRelease BothMemory)
!(dc.run MgRelease AntiMemory)
!(dc.run MgRelease (CheckNow OpenAsOpen))
!(dc.run MgRelease (CheckNow AntiAsOpen))
!(dc.run MgRelease (CheckNow StAsOpen))
