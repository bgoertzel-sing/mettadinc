#!/bin/sh
# Rebase check (t-2026-12-25): the old way (DCALC_RUNALL_OLD=1) and the new way of tools/dcalc-run-all.sh at HEAD
# list the same test steps in the same order (the new way adds only queued_sections, its wait for the queued sections), and both list every step of the script on main before the merge (ebcdaee).
# python3 is a stub (records nothing, exits 0), so no section really runs; only the "== <step>" lines are compared.
G="git -c submodule.recurse=false"; cd "$(dirname "$0")/../../.." || exit 2; mkdir -p build; T=$(mktemp -d "$PWD/build/steplists.XXXXXX"); trap "rm -rf $T" EXIT
for v in main:ebcdaee:1 old:HEAD:1 new:HEAD:0; do n=${v%%:*}; r=${v#*:}; o=${r#*:}; r=${r%%:*}
  mkdir -p $T/$n/tools $T/$n/build $T/$n/src/dcalc $T/$n/bin $T/$n/cetta; : > $T/$n/cetta/stub
  $G show $r:tools/dcalc-run-all.sh > $T/$n/tools/dcalc-run-all.sh
  printf '#!/bin/sh\nexit 0\n' > $T/$n/bin/python3; chmod +x $T/$n/bin/python3
  (cd $T/$n; env PATH=$T/$n/bin:$PATH CC=gcc DCALC_CADICAL=x DCALC_CAKE_LPR=x DCALC_CADICAL_SHA256=x DCALC_CAKE_LPR_SHA256=x DCALC_RUNALL_OLD=$o sh tools/dcalc-run-all.sh > out 2>&1)
  sed -n 's/^== \([a-z0-9_]*\).*/\1/p' $T/$n/out > $T/$n.steps; echo "$n ($r, DCALC_RUNALL_OLD=$o): $(wc -l < $T/$n.steps) steps"
done
bad=0
# queued_sections is not a test section: in the new way it waits for the queued sections (dcalc_sched.py --drain)
# and prints their results, just before the resources table; it must be the only extra line, there exactly once.
[ "$(grep -cx queued_sections $T/new.steps)" = 1 ] && [ "$(tail -2 $T/new.steps | head -1)" = queued_sections ] || { echo "FAIL new way: queued_sections not once, just before the last step"; bad=1; }
grep -vx queued_sections $T/new.steps > $T/new.tests
cmp -s $T/old.steps $T/new.tests && echo "PASS old way and new way: same $(wc -l < $T/old.steps) test steps, same order (new way adds only queued_sections, before resources)" || { echo "FAIL old/new step lists differ:"; diff $T/old.steps $T/new.tests; bad=1; }
cmp -s $T/main.steps $T/old.steps && echo "PASS old way = main ebcdaee: same steps, same order" || { echo "FAIL old way vs main ebcdaee:"; diff $T/main.steps $T/old.steps; bad=1; }
[ $(wc -l < $T/new.steps) -gt 90 ] || { echo "FAIL control: fewer than 90 steps found"; bad=1; }
[ $bad = 0 ] && echo "step_lists: PASS" || echo "step_lists: FAIL"; exit $bad
