;; t-2026-12-18-mettadinc-wx-import-nameclash gates (docs/IMPORT-SCOPE.md). No doc05 or doc04 names.
;; IsHome's Walk steps a -> b -> c; the importing modules declare their own step and bad, which must not change Walk,
;; and their own code must keep their own step and bad.
(DC.Module IsHome
  (Profile Crisp)
  (Use Families)
  (Carrier S (Of Symbol) (Enum a b c))
  (Map step (From S) (To S) (Cases (a b) (b c) (c c)))
  (Map bad (From S) (To Bool) (Cases (a False) (b False) (c True)))
  (Machine Walk (States S) (Observe bad bad) (Action go step)))

;; G1: helpers step and bad of IsHome clash with this module's step and bad (different text)
(DC.Module IsLocal
  (Profile Crisp)
  (Use Families)
  (Import IsHome (Only Walk))
  (Carrier T (Of Symbol) (Enum a b c))
  (Map step (From T) (To T) (Cases (a a) (b b) (c c)))
  (Map bad (From T) (To Bool) (Cases (a False) (b True) (c True)))
  (Machine Stay (States T) (Observe bad bad) (Action go step))
  (Carrier LiveWalk (Of Symbol) (Reach Walk (From a)))
  (Machine WalkLaw (States LiveWalk) (Like Walk))
  (BlockPartition WalkLawful (On LiveWalk)
    (Block Lawful (Body ($x) (Not (bad $x))) a)
    (Successor Any Lawful Lawful))
  (Carrier LiveStay (Of Symbol) (Reach Stay (From a)))
  (Machine StayLaw (States LiveStay) (Like Stay))
  (BlockPartition StayLawful (On LiveStay)
    (Block Lawful (Body ($x) (Not (bad $x))) a)
    (Successor Any Lawful Lawful)))

;; G2: the carrier S of IsHome is also declared here, with the same text; step here is the identity on it
(DC.Module IsSame
  (Profile Crisp)
  (Use Families)
  (Import IsHome (Only Walk))
  (Carrier S (Of Symbol) (Enum a b c))
  (Map step (From S) (To S) (Cases (a a) (b b) (c c)))
  (Map good (From S) (To Bool) (Cases (a True) (b False) (c False)))
  (Machine Stay (States S) (Observe good good) (Action go step))
  (Carrier LiveWalk (Of Symbol) (Reach Walk (From a)))
  (Machine WalkLaw (States LiveWalk) (Like Walk))
  (BlockPartition WalkAtA (On LiveWalk)
    (Block A (Body ($x) (good $x)) a)
    (Successor Any A A))
  (Carrier LiveStay (Of Symbol) (Reach Stay (From a)))
  (Machine StayLaw (States LiveStay) (Like Stay))
  (BlockPartition StayAtA (On LiveStay)
    (Block A (Body ($x) (good $x)) a)
    (Successor Any A A)))

;; G3: IsAtomHome uses q both as a map and as an atom of Q; this module declares its own q
(DC.Module IsAtomHome
  (Profile Crisp)
  (Use Families)
  (Carrier Q (Of Symbol) (Enum p q))
  (Map flip (From Q) (To Q) (Cases (p q) (q p)))
  (Map q (From Q) (To Bool) (Cases (p False) (q True)))
  (Machine Flip (States Q) (Observe atq q) (Action go flip)))
(DC.Module IsAtom
  (Profile Crisp)
  (Use Families)
  (Import IsAtomHome (Only Flip))
  (Map q (From Bool) (To Bool) (Cases (False True) (True False)))
  (Carrier LiveFlip (Of Symbol) (Reach Flip (From p)))
  (Machine FlipLaw (States LiveFlip) (Like Flip))
  (BlockPartition FlipAll (On LiveFlip)
    (Block All (Body ($x) True) p)
    (Successor Any All All)))

;; G4: a name on the Only list also declared here
(DC.Module IsDup
  (Profile Crisp)
  (Use Families)
  (Import IsHome (Only Walk))
  (Carrier T (Of Symbol) (Enum a b c))
  (Map stay (From T) (To T) (Cases (a a) (b b) (c c)))
  (Map bad (From T) (To Bool) (Cases (a False) (b True) (c True)))
  (Machine Walk (States T) (Observe bad bad) (Action go stay))
  (Carrier LiveWalk (Of Symbol) (Reach Walk (From a)))
  (Machine WalkLaw (States LiveWalk) (Like Walk))
  (BlockPartition WalkLawful (On LiveWalk)
    (Block Lawful (Body ($x) (Not (bad $x))) a)
    (Successor Any Lawful Lawful)))

;; G5: the qualified name IsHome.step is itself declared here
(DC.Module IsQual
  (Profile Crisp)
  (Use Families)
  (Import IsHome (Only Walk))
  (Carrier T (Of Symbol) (Enum a b c))
  (Map step (From T) (To T) (Cases (a a) (b b) (c c)))
  (Map IsHome.step (From T) (To T) (Cases (a a) (b b) (c c)))
  (Carrier LiveWalk (Of Symbol) (Reach Walk (From a)))
  (Machine WalkLaw (States LiveWalk) (Like Walk))
  (BlockPartition WalkAtA (On LiveWalk)
    (Block A (Body ($x) (Eq $x a)) a)
    (Successor Any A A)))

;; G6: control, no clash: Walk imported, nothing of IsHome declared here
(DC.Module IsPlain
  (Profile Crisp)
  (Use Families)
  (Import IsHome (Only Walk))
  (Carrier LiveWalk (Of Symbol) (Reach Walk (From a)))
  (Machine WalkLaw (States LiveWalk) (Like Walk))
  (BlockPartition WalkAtA (On LiveWalk)
    (Block A (Body ($x) (Eq $x a)) a)
    (Successor Any A A)))

!(dc.run IsLocal (CheckBlockPartition WalkLawful (Of WalkLaw)))
!(dc.run IsLocal (CheckBlockPartition StayLawful (Of StayLaw)))
!(dc.run IsSame (CheckBlockPartition WalkAtA (Of WalkLaw)))
!(dc.run IsSame (CheckBlockPartition StayAtA (Of StayLaw)))
!(dc.run IsAtom (CheckBlockPartition FlipAll (Of FlipLaw)))
!(dc.run IsDup (CheckBlockPartition WalkLawful (Of WalkLaw)))
!(dc.run IsQual (CheckBlockPartition WalkAtA (Of WalkLaw)))
!(dc.run IsPlain (CheckBlockPartition WalkAtA (Of WalkLaw)))
