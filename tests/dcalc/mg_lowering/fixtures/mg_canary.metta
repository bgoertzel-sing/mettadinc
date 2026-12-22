;; T-MG-LOWERING canary (hand-computed).  9 records (Tuple s a), s in {open closed held}, a in {0 1 2}.
;; nag = open and a <= 1: True on (open 0) (open 1).   young = a <= 0.   isopen = s is open.
(DC.Module MgCanary
  (Profile Crisp)
  (Use NatArith Families)
  (Carrier St  (Of Symbol) (Enum open closed held))
  (Carrier Ag  (Of Nat) (Enum 0 1 2))
  (Carrier Rec (Of (Tuple Symbol Nat)) (Product St Ag))
  (Map tick  (From Rec) (To Rec) (Cases ((Tuple $s $a) (Tuple $s (Min 2 (Add $a 1))))))
  (Map close (From Rec) (To Rec) (Cases ((Tuple $s $a) (Tuple closed $a))))
  (Map nag    (From Rec) (To Bool) (Cases ((Tuple $s $a) (And (Eq $s open) (Le $a 1)))))
  (Map young  (From Rec) (To Bool) (Cases ((Tuple $s $a) (Le $a 0))))
  (Map isopen (From Rec) (To Bool) (Cases ((Tuple $s $a) (Eq $s open))))
  (Map below1 (From Rec) (To Bool) (Cases ((Tuple $s $a) (Lt $a 1))))      ; Lt in Cases (mg24 form): True iff a = 0, same as young
  ;; L1: And / Not in Body maps
  (Map both (From Rec) (To Bool) (Body ($x) (And (isopen $x) (young $x))))   ; True only on (open 0)
  (Map anti (From Rec) (To Bool) (Body ($x) (Not (nag $x))))                 ; False on (open 0) (open 1)
  (Map oldopen (From Rec) (To Bool) (Body ($x) (And (isopen $x) (Not (young $x)))))   ; True on (open 1) (open 2)
  ;; L3: parameterised map, base-type To, instantiated by Families
  (Map is-st (Parameters ($k St)) (From Rec) (To Nat) (Body ($x) (If (Eq (GetTuple $x 0) $k) 1 0)))
  (Map closed-flag (From Rec) (To Nat) (Body ($x) (is-st closed $x)))       ; 1 on closed records
  (Machine Nag  (States Rec) (Observe nag nag) (Action tick tick) (Action close close))
  (Machine Both (States Rec) (Observe both both) (ActionsOf Nag))
  (Machine Anti (States Rec) (Observe anti anti) (ActionsOf Nag))
  (Machine OldOpen (States Rec) (Observe oo oldopen) (ActionsOf Nag))
  (Machine Young (States Rec) (Observe y young) (ActionsOf Nag))
  (Machine Clo  (States Rec) (Observe c closed-flag) (ActionsOf Nag))
  ;; L2: Bool Encode maps
  (Representation NagAsNag  (Of Nag) (Encode nag))        ; Checked
  (Representation AntiAsNag (Of Nag) (Encode anti))       ; Checked: same information, opposite answer
  (Representation BothAsNag (Of Nag) (Encode both))       ; Refuted: both is False on (open 1) and (open 2), nag differs
  (Representation IsOpenNag (Of Nag) (Encode isopen))     ; Refuted: (open 1) (open 2) both open, nag differs
  (Representation CloForClo (Of Clo) (Encode closed-flag)); Checked
  (Representation OpenForClo (Of Clo) (Encode isopen))    ; Refuted: (closed 0) (held 0) both not open, closed-flag 1 vs 0 (a wrong parameter binding, open, makes it Checked)
  (Representation YoungClo (Of Clo) (Encode young))       ; Refuted: (open 0) (closed 0) both young
  (Representation OldOpenForBoth (Of Both) (Encode oldopen)) ; Refuted: False on (open 0) and (closed 0), both differs (Not dropped makes oldopen = both: Checked)
  (Representation LtAsYoung (Of Young) (Encode below1)) ; Checked: a<1 iff a<=0 on Nat (Lt read as Le: (open 0) (open 1) both True, young differs, Refuted)
  (Representation LtForNag (Of Nag) (Encode below1))    ; Refuted: (open 0) (closed 0) both below1, nag True vs False
  (Derive OldOpenMemory (MinimizeForQueries OldOpen))
  (Derive BothMemory (MinimizeForQueries Both))
  (Derive AntiMemory (MinimizeForQueries Anti))
  (Derive CloMemory  (MinimizeForQueries Clo))
)
!(dc.run MgCanary (CheckNow NagAsNag))
!(dc.run MgCanary (CheckNow AntiAsNag))
!(dc.run MgCanary (CheckNow BothAsNag))
!(dc.run MgCanary (CheckNow IsOpenNag))
!(dc.run MgCanary (CheckNow CloForClo))
!(dc.run MgCanary (CheckNow OpenForClo))
!(dc.run MgCanary (CheckNow YoungClo))
!(dc.run MgCanary (CheckNow OldOpenForBoth))
!(dc.run MgCanary (CheckNow LtAsYoung))
!(dc.run MgCanary (CheckNow LtForNag))
!(dc.run MgCanary BothMemory)
!(dc.run MgCanary AntiMemory)
!(dc.run MgCanary CloMemory)
!(dc.run MgCanary OldOpenMemory)
