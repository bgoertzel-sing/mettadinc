;; T-BVTABLE fixture source (ours, t-2026-12-16-mettadinc-wx-bvtable): the BitVectors operators on the table engine.
;; make_bvt_fixture.py reads this module, evaluates every map below with Ben's reference evaluator (doc03 ex1 bundle,
;; metta_eval.py), and writes fixtures/bvt_ops.metta: this module plus, for each map f, a Table map exp-f of the
;; reference values and (Implementation agree-f (Ideal f) (Actual exp-f) ...) with Discrete distances, so
;; (CheckImplementation agree-f (Grade 1 0)) is Checked exactly when the engine's table equals the reference.
(DC.Module BvtOps
  (Profile Graded)
  (Use BitVectors Contracts NatArith)
  (Carrier W (Of (BitVector 4)) (All))
  (Carrier W2 (Of (BitVector 2)) (All))
  (Carrier W1 (Of (BitVector 1)) (All))
  (Carrier WW (Of (Tuple (BitVector 4) (BitVector 4))) (Product W W))
  (Carrier Cnt (Of Nat) (Enum 0 1 2 3 4 5))
  (Map set2 (From W) (To W) (Body ($w) (SetBit $w 2 1)))
  (Map clr0 (From W) (To W) (Body ($w) (SetBit $w 0 0)))
  (Map set3 (From W) (To W) (Body ($w) (SetBit $w 3 1)))
  (Map mid (From W) (To W2) (Body ($w) (Slice $w 1 2)))
  (Map top (From W) (To W2) (Body ($w) (Slice $w 2 3)))
  (Map low (From W) (To W1) (Body ($w) (Slice $w 0 0)))
  (Map pop (From W) (To Cnt) (Body ($w) (PopCount $w)))
  (Map pop-lo (From W) (To Cnt) (Body ($w) (PopCount (Slice $w 0 1))))
  (Map even (From W) (To Cnt) (Body ($w) (If (IsZero (Slice $w 0 0)) 1 0)))
  (Map or (From WW) (To W) (Body ($p) (BitOr (GetTuple $p 0) (GetTuple $p 1))))
  (Map and (From WW) (To W) (Body ($p) (BitAnd (GetTuple $p 0) (GetTuple $p 1))))
  (Map xor (From WW) (To W) (Body ($p) (BitXor (GetTuple $p 0) (GetTuple $p 1))))
  (Map pop-or (From WW) (To Cnt) (Body ($p) (PopCount (BitOr (GetTuple $p 0) (GetTuple $p 1)))))
  (Map same-top (From WW) (To Cnt) (Body ($p) (If (Eq (Slice (GetTuple $p 0) 2 3) (Slice (GetTuple $p 1) 2 3)) 1 0)))
  (Map pop-next (From W) (To Cnt) (Body ($w) (Add (PopCount $w) 1)))
  ;; Meet (doc03 s3.13 l.1174: the pointwise minimum of tolerances) of two pulled-back distances on Cnt
  (Map frac (From Cnt) (To Rational01) (Body ($n) (Div $n 10)))
  (Map conf (From Cnt) (To Rational01) (Body ($n) (Div $n (Add $n 4))))
  (Tolerance D01 (On Rational01) (OneMinusAbsoluteDifference))
  (Tolerance CntMeet (On Cnt) (Meet (Pullback frac D01) (Pullback conf D01)))
  (Tolerance SameW (On W) (Discrete))
  (Tolerance SameW2 (On W2) (Discrete))
  (Tolerance SameW1 (On W1) (Discrete))
  (Tolerance SameWW (On WW) (Discrete))
  (Tolerance SameCnt (On Cnt) (Discrete))
  ;; Subset of a BitVector carrier through a Body predicate with IsZero
  (Map is-even (From W) (To Bool) (Body ($w) (IsZero (Slice $w 0 0))))
  (Carrier Evens (Of (BitVector 4)) (Subset W is-even)))
