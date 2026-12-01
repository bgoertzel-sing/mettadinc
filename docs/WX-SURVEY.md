# WX-SURVEY: why the worked-example requests come back Unsupported (survey only)

## Summary

There is ONE report for this survey: `tests/dcalc/examples_e2e/survey/SURVEY.md`. This file only points to it.
The numbers below are as of review 4. If they ever differ from the report, the report is right.

The report covers the 253 beyond-release Unsupported rows of docs 03-06. It gives the cause catalogue with each row's
chain status (48 probed, 7 probe-answered, 68 first-only, 130 suspected), per-cause spec references, release-1 status
and soundness risks. It also gives the task order: 13 tasks in 12 ranked steps covering 208 rows (T-DPROC and T-LAWMAP ranked as one pair), ordered by rows per unit of work,
and the counts are upper bounds for first-only and suspected chains. Then come the per-task gates, mutants and open
questions. The remaining rows are 1 missing-artifact row (ex1 7, Hyperseed registry), a deferred bucket of 41 rows
(Statistics, Parallel or BoundedSets, which are libraries outside `M4_LIBS`) and 3 downstream-only rows.

The data and scripts sit next to the report: `cause_table.tsv`, `classify.py`, `catalogue.py`, `order.py`,
`order_out.txt`, `run_probe.sh`, `probes/` (the exact commands are in `probes/probes.sh`), `canary/` and
`unsupported_beyond.tsv`. All paths are relative to that directory.
