;; T-RESIDUE canary: a variable as k.  The whole module is InvalidInput (unbound variable), so it is answered nowhere.
(DC.Module StagedCanaryVar
  (Profile Graded)
  (Carrier Pos (Of Symbol) (Enum s0 s1 s2 s3 s4 s5))
  (Carrier Flag (Of Symbol) (Enum Off On))
  (Map stay (From Pos) (To Pos) (Table (s0 s0) (s1 s1) (s2 s2) (s3 s3) (s4 s4) (s5 s5)))
  (Map step (From Pos) (To Pos) (Table (s0 s1) (s1 s2) (s2 s3) (s3 s4) (s4 s5) (s5 s5)))
  (Map flag (From Pos) (To Flag) (Table (s0 Off) (s1 Off) (s2 Off) (s3 Off) (s4 Off) (s5 On)))
  (Machine Run (States Pos) (Observe flag flag) (Action stay stay) (Action step step))
  (Representation FlagOnly (Of Run) (Encode flag))
    (Derive BadVar (Refine FlagOnly (Preserve Encoding) (Until (Steps $k)))))
!(dc.run StagedCanaryVar BadVar)
