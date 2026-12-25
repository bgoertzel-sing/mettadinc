# Join of steps 21 and 22: records

Joined commit under test: 65ec306bb7e3ae2633cd55b92b520a4faa66ec66. All logs of the joined program use one binary, sha256 593265d9d8bce5f37bfedf84b0d0224ba0144dc0c1b7f60d290dccb72849249c.

| File | Content |
|---|---|
| runall_full.log, runall_summary.txt | Full run-all on 65ec306b. rc 1: cetta_smoke failed because the cetta submodule directory was empty; m5_weakbarbed was skipped as a result. |
| rerun_cetta.log | cetta_smoke, m5_weakbarbed and m5_gates on the same commit and binary, with the submodule at its pin 4c285a97. rc 0. |
| empty_cetta_check.log | Test of the check in tools/dcalc-run-all.sh that stops the run when the cetta directory is empty. Added after the full run, which used the script without it. |
| gates.log | Gates and mutants of both steps, e2e_fresh and wx_until_gates on the merge 7569340 (same binary). |
| bytediff.log, bytediff_join.tsv, check_bytediff.log | Answers of main ece0188 against the joined binary in both modes, and the comparison of the changed rows with those of steps 21 and 22. |
| engine_union.log | Files under src/dcalc against main, step 21 and step 22. |
| lcr_overflow_mutant.log | The cost overflow gate case in m6rest, with and without the engine's check. |

`sha256sum -c SHA256SUMS` checks the files.
