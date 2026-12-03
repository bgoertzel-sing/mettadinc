;; WX-TRANSFER review 1 F1 (t-2026-12-02-mettadinc-wx-transfer): an importer declaration with the same text as a home
;; dependency is reused only when everything it mentions keeps its home meaning too (deep closure equality).
;; DeepUse declares its own A (Response rb) and a Transfer AB with the same text as DeepHome's AB.  Home AB has defect 1
;; (A responds with ra), so home Chain is InvalidInput.  Reusing the importer's AB would bind the importer's A
;; (defect 0) and make Use Chain Checked: a wrong Checked.  AB must be copied as DeepHome__AB over DeepHome__A.
(DC.Module DeepHome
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
  (MethodSystem C (States S) (Methods M) (Response rb))
  (Transfer AB (Source A) (Target B) (StatePullback id-s) (MethodPushforward id-m))
  (Transfer BC (Source B) (Target C) (StatePullback id-s) (MethodPushforward id-m))
  (Derive ABchecked (CheckTransfer AB))
  (Derive BCchecked (CheckTransfer BC))
  (Derive Chain (ComposeTransfers (Output ABchecked Transfer) (Output BCchecked Transfer))))
(DC.Module DeepUse
  (Profile Crisp)
  (Use Transfers)
  (Import DeepHome (Only S M R B C BC Chain))
  (Map rb (From (Product S M)) (To R) (Cases ((Tuple s0 m0) 0) ((Tuple s0 m1) 1) ((Tuple s1 m0) 1) ((Tuple s1 m1) 0)))
  (Map id-s (From S) (To S) (Cases (s0 s0) (s1 s1)))
  (Map id-m (From M) (To M) (Cases (m0 m0) (m1 m1)))
  (MethodSystem A (States S) (Methods M) (Response rb))
  (Transfer AB (Source A) (Target B) (StatePullback id-s) (MethodPushforward id-m)))
!(dc.run DeepHome Chain)
!(dc.run DeepUse Chain)
!(dc.run DeepUse (CheckTransfer AB))
!(dc.run DeepUse (CheckTransfer BC))
