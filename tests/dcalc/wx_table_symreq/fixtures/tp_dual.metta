;; T-TABLE-SYMREQ cross-check fixture: a symbolic module (BitVectors operators both engines read: SetBit, Slice,
;; IsZero, Not) run as written (symbolic engine) and enumerated (run_table_symreq.py xcheck switches (Carriers
;; Symbolic) to (Carriers Enumerated) and adds Families).  Representatives are numerals, read as words on both
;; engines (ops_bpart.c rep_value).  Known answers (by hand, W = the 3-bit words 0..7):
;;   TopSplit/ByTop holds; LowSplit/ByTop Constancy (top differs at 4 inside L0); LowSplit/ByLow holds;
;;   LowWrong/ByLow Stability (set0 takes 0 to 1, outside L0); TopOnly/ByTop Coverage at 4;
;;   Overlap/ByTop Disjointness at 2 (bit 2 clear, bit 1 set: in T0 and in M0); BadRep/ByTop Membership (4 is not in T0).
(DC.Module DualBits
  (Profile (Dynamics Deterministic) (Values Crisp) (Carriers Symbolic))
  (Use BitVectors)
  (Carrier W (Of (BitVector 3)) (All))
  (Carrier W1 (Of (BitVector 1)) (All))
  (Map set0 (From W) (To W) (Body ($x) (SetBit $x 0 1)))
  (Map clr0 (From W) (To W) (Body ($x) (SetBit $x 0 0)))
  (Map top  (From W) (To W1) (Body ($x) (Slice $x 2 2)))
  (Map low  (From W) (To W1) (Body ($x) (Slice $x 0 0)))
  (Machine ByTop (States W) (Observe top top) (Action set0 set0) (Action clr0 clr0))
  (Machine ByLow (States W) (Observe low low) (Action set0 set0) (Action clr0 clr0))
  (BlockPartition TopSplit (On W)
    (Block T0 (Body ($x) (IsZero (Slice $x 2 2))) 0) (Block T1 (Body ($x) (Not (IsZero (Slice $x 2 2)))) 4)
    (Successor set0 T0 T0) (Successor clr0 T0 T0) (Successor set0 T1 T1) (Successor clr0 T1 T1))
  (BlockPartition LowSplit (On W)
    (Block L0 (Body ($x) (IsZero (Slice $x 0 0))) 0) (Block L1 (Body ($x) (Not (IsZero (Slice $x 0 0)))) 1)
    (Successor set0 L0 L1) (Successor clr0 L0 L0) (Successor set0 L1 L1) (Successor clr0 L1 L0))
  (BlockPartition LowWrong (On W)
    (Block L0 (Body ($x) (IsZero (Slice $x 0 0))) 0) (Block L1 (Body ($x) (Not (IsZero (Slice $x 0 0)))) 1)
    (Successor set0 L0 L0) (Successor clr0 L0 L0) (Successor set0 L1 L1) (Successor clr0 L1 L0))
  (BlockPartition TopOnly (On W)
    (Block T0 (Body ($x) (IsZero (Slice $x 2 2))) 0)
    (Successor set0 T0 T0) (Successor clr0 T0 T0))
  (BlockPartition Overlap (On W)
    (Block T0 (Body ($x) (IsZero (Slice $x 2 2))) 0) (Block M0 (Body ($x) (Not (And (IsZero (Slice $x 2 2)) (IsZero (Slice $x 1 1))))) 2)
    (Successor set0 T0 T0) (Successor clr0 T0 T0) (Successor set0 M0 M0) (Successor clr0 M0 M0))
  (BlockPartition BadRep (On W)
    (Block T0 (Body ($x) (IsZero (Slice $x 2 2))) 4) (Block T1 (Body ($x) (Not (IsZero (Slice $x 2 2)))) 5)
    (Successor set0 T0 T0) (Successor clr0 T0 T0) (Successor set0 T1 T1) (Successor clr0 T1 T1)))
!(dc.run DualBits (CheckBlockPartition TopSplit (Of ByTop)))
!(dc.run DualBits (CheckBlockPartition LowSplit (Of ByTop)))
!(dc.run DualBits (CheckBlockPartition LowSplit (Of ByLow)))
!(dc.run DualBits (CheckBlockPartition LowWrong (Of ByLow)))
!(dc.run DualBits (CheckBlockPartition TopOnly (Of ByTop)))
!(dc.run DualBits (CheckBlockPartition Overlap (Of ByTop)))
!(dc.run DualBits (CheckBlockPartition BadRep (Of ByTop)))
