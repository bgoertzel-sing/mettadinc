;; WX-RATARITH exact-value gates (t-2026-12-17-mettadinc-wx-ratarith), doc05 s7.1 l.1996 and library table l.2914
;; (RationalArith: Le, Lt, Min, Max on Rational and Int), canonical rationals as the implementation guide l.636.
;; Every case maps a singleton carrier into a singleton carrier holding the expected value, so a wrong value is
;; InvalidInput naming it and the right one is Checked.  Release mode: Unsupported (RationalArith is beyond-only).
;; F = 3333333333333333/10^16 is below 1/3 by 1/(3*10^16), but both round to the same double, so any floating
;; point fallback answers Lt/Le/Min/Max on the pair wrongly.
;; RLT: (Lt F (Rat 1 3)) = True; (Lt (Rat 1 3) F) = False; (Lt (Rat 2 4) (Rat 1 2)) = False
(DC.Module RLT
  (Profile Crisp)
  (Use RationalArith)
  (Carrier A0 (Of Int) (Enum 0))
  (Carrier T (Of Bool) (Enum True))
  (Carrier F (Of Bool) (Enum False))
  (Map m0 (From A0) (To T) (Body ($x) (Lt (Add $x (Rat 3333333333333333 10000000000000000)) (Rat 1 3))))
  (Map m1 (From A0) (To F) (Body ($x) (Lt (Add $x (Rat 1 3)) (Rat 3333333333333333 10000000000000000))))
  (Map m2 (From A0) (To F) (Body ($x) (Lt (Add $x (Rat 2 4)) (Rat 1 2))))
  (Map id (From A0) (To A0) (Body ($x) $x))
  (Machine M (States A0) (Observe o m0) (Action a id))
  (Representation R (Of M) (Encode m0)))
!(dc.run RLT (CheckNow R))
;; RLE: (Le (Rat 1 3) F) = False; (Le F (Rat 1 3)) = True; (Le (Rat 2 4) (Rat 1 2)) = True; (Le (Rat 1 -2) (Rat -1 2)) = True
(DC.Module RLE
  (Profile Crisp)
  (Use RationalArith)
  (Carrier A0 (Of Int) (Enum 0))
  (Carrier T (Of Bool) (Enum True))
  (Carrier F (Of Bool) (Enum False))
  (Map m0 (From A0) (To F) (Body ($x) (Le (Add $x (Rat 1 3)) (Rat 3333333333333333 10000000000000000))))
  (Map m1 (From A0) (To T) (Body ($x) (Le (Add $x (Rat 3333333333333333 10000000000000000)) (Rat 1 3))))
  (Map m2 (From A0) (To T) (Body ($x) (Le (Add $x (Rat 2 4)) (Rat 1 2))))
  (Map m3 (From A0) (To T) (Body ($x) (Le (Add $x (Rat 1 -2)) (Rat -1 2))))
  (Map id (From A0) (To A0) (Body ($x) $x))
  (Machine M (States A0) (Observe o m0) (Action a id))
  (Representation R (Of M) (Encode m0)))
!(dc.run RLE (CheckNow R))
;; RMN: (Min (Rat 1 3) F) = F; (Min (Rat 2 4) (Rat 3 4)) = 1/2 (carrier written (Rat 2 4)); (Min 3 (Rat 7 2)) = 3;
;;      the literal (Rat 2 4) itself is the value 1/2
(DC.Module RMN
  (Profile Crisp)
  (Use RationalArith)
  (Carrier A0 (Of Int) (Enum 0))
  (Carrier V0 (Of Rational) (Enum (Rat 3333333333333333 10000000000000000)))
  (Carrier V1 (Of Rational) (Enum (Rat 2 4)))
  (Carrier V2 (Of Int) (Enum 3))
  (Map m0 (From A0) (To V0) (Body ($x) (Min (Add $x (Rat 1 3)) (Rat 3333333333333333 10000000000000000))))
  (Map m1 (From A0) (To V1) (Body ($x) (Min (Add $x (Rat 2 4)) (Rat 3 4))))
  (Map m2 (From A0) (To V2) (Body ($x) (Min (Add $x 3) (Rat 7 2))))
  (Map m3 (From A0) (To V1) (Body ($x) (Rat 2 4)))
  (Map id (From A0) (To A0) (Body ($x) $x))
  (Machine M (States A0) (Observe o m0) (Action a id))
  (Representation R (Of M) (Encode m0)))
!(dc.run RMN (CheckNow R))
;; RMX: (Max F (Rat 1 3)) = 1/3; (Max (Rat 1 -2) (Rat -3 4)) = -1/2; (Max 3 (Rat 6 2)) = 3; (Div (Rat 1 3) (Rat 2 3)) = 1/2
(DC.Module RMX
  (Profile Crisp)
  (Use RationalArith)
  (Carrier A0 (Of Int) (Enum 0))
  (Carrier V0 (Of Rational) (Enum (Rat 1 3)))
  (Carrier V1 (Of Rational) (Enum (Rat -1 2)))
  (Carrier V2 (Of Int) (Enum 3))
  (Carrier V3 (Of Rational) (Enum (Rat 1 2)))
  (Map m0 (From A0) (To V0) (Body ($x) (Max (Add $x (Rat 3333333333333333 10000000000000000)) (Rat 1 3))))
  (Map m1 (From A0) (To V1) (Body ($x) (Max (Add $x (Rat 1 -2)) (Rat -3 4))))
  (Map m2 (From A0) (To V2) (Body ($x) (Max (Add $x 3) (Rat 6 2))))
  (Map m3 (From A0) (To V3) (Body ($x) (Div (Add $x (Rat 1 3)) (Rat 2 3))))
  (Map id (From A0) (To A0) (Body ($x) $x))
  (Machine M (States A0) (Observe o m0) (Action a id))
  (Representation R (Of M) (Encode m0)))
!(dc.run RMX (CheckNow R))
;; RDZ: (Div 1 $x) on x = 0 divides by zero: refused with that reason (no value, so the map is not total)
(DC.Module RDZ
  (Profile Crisp)
  (Use RationalArith)
  (Carrier A0 (Of Int) (Enum 0))
  (Carrier V0 (Of Int) (Enum 0))
  (Map m0 (From A0) (To V0) (Body ($x) (Div 1 $x)))
  (Map id (From A0) (To A0) (Body ($x) $x))
  (Machine M (States A0) (Observe o m0) (Action a id))
  (Representation R (Of M) (Encode m0)))
!(dc.run RDZ (CheckNow R))
;; RZD: (Rat 1 0) is no rational: refused with that reason
(DC.Module RZD
  (Profile Crisp)
  (Use RationalArith)
  (Carrier A0 (Of Int) (Enum 0))
  (Carrier V0 (Of Int) (Enum 0))
  (Map m0 (From A0) (To V0) (Body ($x) (Add $x (Rat 1 0))))
  (Map id (From A0) (To A0) (Body ($x) $x))
  (Machine M (States A0) (Observe o m0) (Action a id))
  (Representation R (Of M) (Encode m0)))
!(dc.run RZD (CheckNow R))
;; RNO: the same Lt as RLT m0 without (Use RationalArith): not evaluated (no opt-in), never Checked
(DC.Module RNO
  (Profile Crisp)
  (Carrier A0 (Of Int) (Enum 0))
  (Carrier T (Of Bool) (Enum True))
  (Map m0 (From A0) (To T) (Body ($x) (Lt (Add $x (Rat 3333333333333333 10000000000000000)) (Rat 1 3))))
  (Map id (From A0) (To A0) (Body ($x) $x))
  (Machine M (States A0) (Observe o m0) (Action a id))
  (Representation R (Of M) (Encode m0)))
!(dc.run RNO (CheckNow R))
