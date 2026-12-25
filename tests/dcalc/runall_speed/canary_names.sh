#!/bin/sh
# Review gap 1 canary: compare_runs.py on the two committed runs says SAME; then, for each of wx_sym, wx_dproc,
# wx_bvtable and wx_small, a copy of the new run with ONE caught mutant name removed must make it say DIFFERENT
# for that section, and so must a copy with one name renamed (same PASS count).  Usage: sh tests/dcalc/runall_speed/canary_names.sh   (from the repository root)
set -u
D=tests/dcalc/runall_speed; L=$D/logs
OLD="$L/old_65ec306b_runall.log $L/old_65ec306b_build"; NEWLOG=$L/new_6f204e9_runall.log
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT; bad=0
if python3 $D/compare_runs.py $OLD $NEWLOG $L/new_6f204e9_build > "$TMP/base.out"; then
  echo "PASS  committed logs: $(tail -1 "$TMP/base.out")"
else echo "FAIL  committed logs: $(tail -1 "$TMP/base.out")"; bad=1; fi
for s in wx_sym wx_dproc wx_bvtable wx_small; do
  rm -rf "$TMP/b"; cp -r $L/new_6f204e9_build "$TMP/b"
  f="$TMP/b/${s}_mutants.out"; n=$(grep -n '^PASS ' "$f" | tail -1); line=${n%%:*}
  sed -i "${line}d" "$f"   # drop the last caught name
  python3 $D/compare_runs.py $OLD $NEWLOG "$TMP/b" > "$TMP/$s.out"; r=$?
  w=$(tail -1 "$TMP/$s.out")
  case "$r:$w" in 1:*DIFFERENT*${s}_mutants*) echo "PASS  ${s}_mutants without '$(echo "${n#*:}" | cut -c1-50)': $w";;
    *) echo "FAIL  ${s}_mutants without one name: rc=$r $w"; bad=1;; esac
  # same PASS count, one name changed: only the name check can see this
  rm -rf "$TMP/b"; cp -r $L/new_6f204e9_build "$TMP/b"; f="$TMP/b/${s}_mutants.out"
  sed -i "${line}s/^PASS  */PASS  renamed_by_canary_/" "$f"
  python3 $D/compare_runs.py $OLD $NEWLOG "$TMP/b" > "$TMP/$s.r.out"; r=$?; w=$(tail -1 "$TMP/$s.r.out")
  case "$r:$w" in 1:*DIFFERENT*${s}_mutants*) echo "PASS  ${s}_mutants with that name renamed (PASS count unchanged): $w";;
    *) echo "FAIL  ${s}_mutants with one name renamed: rc=$r $w"; bad=1;; esac
done
echo "canary_names: $([ $bad = 0 ] && echo PASS || echo FAIL)"; exit $bad
