# Overflow flags that were never read (src/dcalc)

Task t-2026-12-24-mettadinc-wx-ex1-forkunion-wide; fixed in release mode too, by decision of cos (answer 1).
Found by a text scan for functions with a local `ovf` that is passed on but never read, then by reading each one. A second
scan looked for a flag that is used again after its last read (table below). Neither scan finds a flag that is read only on some paths.

| place | effect of an overflow | verdict |
|---|---|---|
| graded.c dc_g_excess | the pair counted as 0: wrong Checked (CheckNow, CheckBehavioral, MeasureBehavioral, tested) | fixed: Unsupported |
| graded.c dc_g_update_defect | same (CheckUpdates, tested) | fixed: Unsupported |
| ops_graded.c merge_defect | same (CheckUpdates with a Merge port, tested) | fixed: Unsupported |
| ops_kernels.c intransitive | the triple counted as transitive: wrong Checked (CheckTransitive, tested); also the replay in PathClosure | fixed: exact beyond release, Unsupported in release |
| ops_graded.c tol_separated | the tolerance counts as not separated, so the result claims only Observer equality | safe, unchanged |
| ops_transfers.c CheckTransferHive edges, TransportSkill | none: metric 0 compares values and never subtracts | safe, unchanged |
| ops_mon.c mn_mass, stoch.c st_reach_succ, maprules.c dc_mr_mass_row | none: the flag belongs to the constants 0 and 1 | safe, unchanged |
| ops_est.c rat_sx, ops_m7.c m7_rsym | prints a ratio of two int64 counts; reducing it cannot leave 64 bits (only -2^63 could) | safe, unchanged |

## Flags used again after their last read

| place | effect of an overflow | verdict |
|---|---|---|
| ops_hives.c hv_lcr, cost = 2 (T - P) | the reported cost could be wrong; P, T and the dual value are checked before it | found by reading, no example found; flag now read again: Unsupported. No gate case covers it |
| ops_graded.c word_witness, query distance | by reading: the same distances were computed for the seed, where an overflow already refuses the request | safe, unchanged |
| stoch.c positive dimension, candidate check | these are DcQ values: only the 1 GiB memory cap (or a division by zero) sets the flag. The candidate would be shown as Rejected and the upper bound stays at the lumped size, which is still a valid bound | by reading, not tested; unchanged |
| stoch.c st_minor_sx, determinant in the certificate | same cap only; the printed determinant could be wrong, the interval is not | by reading, not tested; unchanged, listed as open |
