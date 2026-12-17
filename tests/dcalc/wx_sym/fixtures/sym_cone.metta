;; t-2026-12-16-mettadinc-wx-sym, cause MinimizeForQueries past the partition engine (ex2 BobQuotient, and
;; BobLiveQuotient on a reach carrier).  Past 256 classes / 64 tests, or on a reach carrier, the observation cone
;; (supports, closed under the updates) is proved an exact projection by one two-copy LRAT proof and its
;; 2^K configurations are enumerated, K <= SYM_CONE_ENUM_MAXW = 18; on a reach carrier the reach machine must
;; preserve the cone and the scope is the closure of the projected start word.  Wider cones are refused.
(DC.Module SCQ
  (Profile (Dynamics Deterministic) (Values Crisp) (Carriers Symbolic))
  (Use BitVectors)
  (Carrier W (Of (BitVector 16)) (All))
  (Carrier V (Of (BitVector 24)) (All))
  (Carrier Live (Of (BitVector 16)) (Reach Ring (From 1)))
  (Carrier Leak (Of (BitVector 16)) (Reach Ring2 (From 1)))
  (Carrier B1 (Of (BitVector 1)) (All))
  (Map rot10 (From W) (To W) (Body ($x) (RotateRange $x 0 9)))
  (Map pull12 (From W) (To W) (Body ($x) (SwapBits $x 0 12)))
  (Map b0 (From W) (To B1) (Body ($x) (BitAt $x 0)))
  (Map rot20 (From V) (To V) (Body ($x) (RotateRange $x 0 19)))
  (Map v0 (From V) (To B1) (Body ($x) (BitAt $x 0)))
  (Machine Ring (States W) (Observe o b0) (Action r rot10))
  (Machine Ring2 (States W) (Observe o b0) (Action r rot10) (Action s pull12))
  (Machine LiveRing (States Live) (Observe o b0) (Action r rot10))
  (Machine LeakRing (States Leak) (Observe o b0) (Action r rot10))
  (Machine Wide (States V) (Observe o v0) (Action r rot20))
  (Derive RingQ (MinimizeForQueries Ring))
  (Derive LiveQ (MinimizeForQueries LiveRing))
  (Derive LeakQ (MinimizeForQueries LeakRing))
  (Derive WideQ (MinimizeForQueries Wide)))
!(dc.run SCQ RingQ)
!(dc.run SCQ LiveQ)
!(dc.run SCQ LeakQ)
!(dc.run SCQ WideQ)
