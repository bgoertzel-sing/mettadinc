#!/bin/sh
# A7: the old way (DCALC_RUNALL_OLD=1) issues exactly the commands of the script on main before this merge (ebcdaee; rebase 2026-12-25, was ece0188). The stub cetta dir passes the empty-submodule check. python3 is a stub that records its arguments.
G="git -c submodule.recurse=false"; cd "$(dirname "$0")/../../.." || exit 2; mkdir -p build; T=$(mktemp -d "$PWD/build/oldway.XXXXXX"); trap "rm -rf $T" EXIT
for v in base:ebcdaee old:HEAD new:HEAD; do n=${v%%:*}; r=${v##*:}; mkdir -p $T/$n/tools $T/$n/build $T/$n/src/dcalc $T/$n/bin $T/$n/cetta; : > $T/$n/cetta/stub
$G show $r:tools/dcalc-run-all.sh > $T/$n/tools/dcalc-run-all.sh
printf '#!/bin/sh\nprintf "%%s\\n" "$@" "cache=${DCALC_CACHE:-none}" -- >> "$TRACE"\nexit 0\n' > $T/$n/bin/python3; chmod +x $T/$n/bin/python3
O=0; [ $n = old ] && O=1
(cd $T/$n; env TRACE=$T/$n/trace PATH=$T/$n/bin:$PATH CC=gcc DCALC_CADICAL=x DCALC_CAKE_LPR=x DCALC_CADICAL_SHA256=x DCALC_CAKE_LPR_SHA256=x DCALC_CACHE=/stale DCALC_RUNALL_OLD=$O sh tools/dcalc-run-all.sh > out 2>&1; echo "$n rc=$? calls=$(grep -c '^--$' trace) sections=$(grep -c '^== ' out)")
sed -i "s#$T/$n/#ROOT/#g; s#cache=/stale#cache=none#" $T/$n/trace; done
cmp $T/base/trace $T/old/trace || { echo "FAIL old way differs from the script at ebcdaee (main before this merge)"; exit 1; }
cmp -s $T/base/trace $T/new/trace && { echo "FAIL control: the new way should differ"; exit 1; }
echo "PASS old way = script at ebcdaee (main before this merge), same calls in the same order, no cache; control: the new way differs"
