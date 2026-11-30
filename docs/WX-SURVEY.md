# WX-SURVEY: why the worked-example requests come back Unsupported (survey only)

## Summary

There is now ONE report for this survey (review 1 asked for a single report):
`tests/dcalc/examples_e2e/survey/SURVEY.md`.

It covers the 253 beyond-release Unsupported rows of docs 03-06, the cause catalogue with chain status
(probed / first-only / suspected), per-cause spec references, release-1 status and soundness risks, the
regenerated task order (10 ranked tasks; counts for first-only chains are upper bounds), per-task gates,
mutants and open questions, and the deferred bucket (50 rows that need RationalArith, Statistics, Parallel
or BoundedSets, libraries outside `M4_LIBS`).

The data and scripts sit next to it: `cause_table.tsv`, `classify.py`, `order.py`, `order_out.txt`,
`run_probe.sh`, `probes/`, `unsupported_beyond.tsv`. All paths are relative to that directory.
