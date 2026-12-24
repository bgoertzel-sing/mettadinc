# Step 1 (t-2026-12-22-mettadinc-wx-mg-pairs): mg rows whose first refusal is the Pairs restriction

Base d4e379ec02a574b8239addf16642f3746cdde95d, dcalc sha256 ea59d2f5c27149a196a854a0dd77700d7f83146b32e3d20503836154380f9484, run: `dcalc --beyond-release memory_goals.metta` in docs/e0/docs/04_omega_memory_goals_part1/validation_bundle (rc=0, 92 output lines).

`grep -n Pairs` on that output matches exactly lines 83-89, and nothing else:

| mg | request | first refusal (Reason, cut) |
|---|---|---|
| 83 | `(CheckImplementation OrderSwapFloor (Grade 1 (Rat 1 2)))` | CheckImplementation: Implementation OrderSwapFloor: (Pairs same-stimulus) restricts the claim to a pair relation, which the table engine does not evaluate (it audits all pairs of Audit) |
| 84 | `(CheckImplementation OrderSwapDamped (Grade 1 (Rat 1 2)))` | CheckImplementation: Implementation OrderSwapDamped: (Pairs same-stimulus) restricts the claim to a pair relation, which the table engine does not evaluate (it audits all pairs of Audit) |
| 85 | `(CheckImplementation OrderSwapSettled (Grade 1 (Rat 1 2)))` | CheckImplementation: Implementation OrderSwapSettled: (Pairs same-stimulus) restricts the claim to a pair relation, which the table engine does not evaluate (it audits all pairs of Audit) |
| 86 | `(CheckImplementation OrderSwapSettled (Grade 1 (Rat 1 4)))` | CheckImplementation: Implementation OrderSwapSettled: (Pairs same-stimulus) restricts the claim to a pair relation, which the table engine does not evaluate (it audits all pairs of Audit) |
| 87 | `(CheckImplementation NearBoundaryFloor (Grade (Rat 1 2) (Rat 3 4)))` | CheckImplementation: Implementation NearBoundaryFloor: (Pairs near-boundary) restricts the claim to a pair relation, which the table engine does not evaluate (it audits all pairs of Audit) |
| 88 | `(CheckImplementation NearBoundaryFloor (Grade (Rat 1 2) (Rat 1 2)))` | CheckImplementation: Implementation NearBoundaryFloor: (Pairs near-boundary) restricts the claim to a pair relation, which the table engine does not evaluate (it audits all pairs of Audit) |
| 89 | `(CheckImplementation NearBoundaryDamped (Grade (Rat 1 2) (Rat 5 8)))` | CheckImplementation: Implementation NearBoundaryDamped: (Pairs near-boundary) restricts the claim to a pair relation, which the table engine does not evaluate (it audits all pairs of Audit) |
