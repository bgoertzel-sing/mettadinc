;; WX-TRANSFER-2 Do3 (wx-transfer review 2 F1): a module that imports a name via Only and also declares it is
;; InvalidInput (two declarations of one name; before this check the inliner kept both and a request read the first,
;; answering Refuted).  DupOk is the control: the same import without a redeclaration answers.  DupSym (review 1 high):
;; the redeclaration may use any declaration head, here a Symmetry named like the imported Transfer AB.
(DC.Module DupHome
  (Profile Crisp)
  (Use Transfers)
  (Carrier S (Of Symbol) (Enum s0 s1))
  (Carrier M (Of Symbol) (Enum m0 m1))
  (Carrier R (Of Nat) (Enum 0 1))
  (Map ra (From (Product S M)) (To R) (Cases ((Tuple s0 m0) 0) ((Tuple s0 m1) 1) ((Tuple s1 m0) 1) ((Tuple s1 m1) 1)))
  (Map rb (From (Product S M)) (To R) (Cases ((Tuple s0 m0) 0) ((Tuple s0 m1) 1) ((Tuple s1 m0) 1) ((Tuple s1 m1) 0)))
  (Map id-s (From S) (To S) (Cases (s0 s0) (s1 s1)))
  (Map id-m (From M) (To M) (Cases (m0 m0) (m1 m1)))
  (MethodSystem A (States S) (Methods M) (Response ra))
  (MethodSystem B (States S) (Methods M) (Response rb))
  (Transfer AB (Source A) (Target B) (StatePullback id-s) (MethodPushforward id-m)))
(DC.Module DupOk
  (Profile Crisp)
  (Use Transfers)
  (Import DupHome (Only S M R A B AB)))
(DC.Module DupMs
  (Profile Crisp)
  (Use Transfers)
  (Import DupHome (Only S M R A B AB))
  (MethodSystem B (States S) (Methods M) (Response ra)))
(DC.Module DupMap
  (Profile Crisp)
  (Use Transfers)
  (Import DupHome (Only S M R ra A B AB))
  (Map ra (From (Product S M)) (To R) (Cases ((Tuple s0 m0) 0) ((Tuple s0 m1) 1) ((Tuple s1 m0) 1) ((Tuple s1 m1) 0))))
(DC.Module DupSym
  (Profile Crisp)
  (Use Transfers)
  (Import DupHome (Only S M R id-s id-m A B AB))
  (Symmetry AB (Of A) (States id-s) (Methods id-m)))
!(dc.run DupOk (CheckTransfer AB))
!(dc.run DupOk (CheckTransfer AB (Metric ExpectedReward)))
!(dc.run DupMs (CheckTransfer AB))
!(dc.run DupMap (CheckTransfer AB))
!(dc.run DupSym (CheckTransfer AB))
