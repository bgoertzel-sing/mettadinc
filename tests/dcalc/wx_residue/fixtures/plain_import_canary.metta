;; T-RESIDUE step 3 canary: a same-file (Import M (Only ..)) in a module without (Use Contracts|Transfers|Families).
;; Hand answers (beyond): FlagOnly keeps the observation, so CheckNow is Checked; CheckUpdates is Refuted:
;; s0 and s1 both show Off, step sends them to s1 (Off) and s2 (On).  MinimizeForQueries: 3 classes.
(DC.Module Home
  (Profile Crisp)
  (Carrier Pos (Of Symbol) (Enum s0 s1 s2))
  (Carrier Flag (Of Symbol) (Enum Off On))
  (Map step (From Pos) (To Pos) (Table (s0 s1) (s1 s2) (s2 s2)))
  (Map flag (From Pos) (To Flag) (Table (s0 Off) (s1 Off) (s2 On)))
  (Machine Run (States Pos) (Observe flag flag) (Action step step)))
(DC.Module Guest
  (Profile Crisp)
  (Import Home (Only Pos Flag step flag))
  (Machine Run2 (States Pos) (Observe flag flag) (Action step step))
  (Representation FlagOnly (Of Run2) (Encode flag))
  (Derive Quotient (MinimizeForQueries Run2)))
(DC.Module GuestMissing
  (Profile Crisp)
  (Import Home (Only Pos Flag flag))
  (Machine Run3 (States Pos) (Observe flag flag) (Action step step))
  (Representation FlagOnly3 (Of Run3) (Encode flag)))
!(dc.run Guest (CheckNow FlagOnly))
!(dc.run Guest (CheckUpdates FlagOnly))
!(dc.run Guest Quotient)
!(dc.run GuestMissing (CheckNow FlagOnly3))
