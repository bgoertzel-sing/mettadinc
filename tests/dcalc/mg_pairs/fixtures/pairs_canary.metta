;; mg_pairs canary (t-2026-12-22-mettadinc-wx-mg-pairs), hand-computed.
;; X = {0, 1} (Of Int; Pairs maps From (Tuple Int Int) as in doc04 l.2218-2243); f = f-hat = identity; Gap = OneMinusAbsoluteDifference, so E = D = min(1, |p - q|).
;; Grade (0, 0): a pair (xh, x) holds iff |xh - x| = 0.
;;   NoPairs : 4 pairs, (0,1) violates -> Refuted, witness 0 / 1.
;;   Diag    : Pairs diag accepts (0,0),(1,1) -> Checked, AuditedPairs 2.
;;   AllTrue : Pairs all accepts 4 pairs -> Refuted, same witness as NoPairs.
;;   NoneTrue: Pairs none accepts 0 pairs -> Checked, AuditedPairs 0.
;;   Missing (module PairsMissing): Pairs names no declared map -> InvalidInput (load-time, whole module).
;;   NotBool : Pairs map has To Rational -> InvalidInput.
;;   Partial : Pairs map has a value only at (0,0) -> Unsupported.
;;   Bound edge (NoPairs): Grade (0, 15/16): gap 1 > 15/16 -> Refuted; Grade (0, 1): gap 1 = bound, not above it -> Checked, AuditedPairs 4.
(DC.Module PairsCanary
  (Profile Graded)
  (Use Contracts)
  (Carrier X (Of Int) (Enum 0 1))
  (Map f (From X) (To Rational) (Body ($x) (Add (Mul 1 $x) 0)))
  (Map f-hat (From X) (To Rational) (Body ($x) (Add (Mul 1 $x) 0)))
  (Tolerance Gap (On Rational) (OneMinusAbsoluteDifference))
  (Map diag (From (Tuple Int Int)) (To Bool) (Cases ((Tuple $a $b) (Eq $a $b))))
  (Map all (From (Tuple Int Int)) (To Bool) (Cases ((Tuple $a $b) True)))
  (Map none (From (Tuple Int Int)) (To Bool) (Cases ((Tuple $a $b) False)))
  (Map notbool (From (Tuple Int Int)) (To Rational) (Cases ((Tuple $a $b) 0)))
  (Map partial (From (Tuple Int Int)) (To Bool) (Cases ((Tuple 0 0) True)))
  (Implementation NoPairs (Ideal f) (Actual f-hat) (Audit X) (InputDistance Gap) (OutputDistance Gap))
  (Implementation Diag (Ideal f) (Actual f-hat) (Audit X) (InputDistance Gap) (OutputDistance Gap) (Pairs diag))
  (Implementation AllTrue (Ideal f) (Actual f-hat) (Audit X) (InputDistance Gap) (OutputDistance Gap) (Pairs all))
  (Implementation NoneTrue (Ideal f) (Actual f-hat) (Audit X) (InputDistance Gap) (OutputDistance Gap) (Pairs none))
  (Implementation NotBool (Ideal f) (Actual f-hat) (Audit X) (InputDistance Gap) (OutputDistance Gap) (Pairs notbool))
  (Implementation Partial (Ideal f) (Actual f-hat) (Audit X) (InputDistance Gap) (OutputDistance Gap) (Pairs partial)))
!(dc.run PairsCanary (CheckImplementation NoPairs (Grade 0 0)))
!(dc.run PairsCanary (CheckImplementation Diag (Grade 0 0)))
!(dc.run PairsCanary (CheckImplementation AllTrue (Grade 0 0)))
!(dc.run PairsCanary (CheckImplementation NoneTrue (Grade 0 0)))
!(dc.run PairsCanary (CheckImplementation NotBool (Grade 0 0)))
!(dc.run PairsCanary (CheckImplementation Partial (Grade 0 0)))
!(dc.run PairsCanary (CheckImplementation NoPairs (Grade 0 (Rat 15 16))))
!(dc.run PairsCanary (CheckImplementation NoPairs (Grade 0 1)))
(DC.Module PairsMissing
  (Profile Graded)
  (Use Contracts)
  (Carrier X (Of Int) (Enum 0 1))
  (Map f (From X) (To Rational) (Body ($x) (Add (Mul 1 $x) 0)))
  (Tolerance Gap (On Rational) (OneMinusAbsoluteDifference))
  (Implementation Missing (Ideal f) (Actual f) (Audit X) (InputDistance Gap) (OutputDistance Gap) (Pairs nosuch)))
!(dc.run PairsMissing (CheckImplementation Missing (Grade 0 0)))
