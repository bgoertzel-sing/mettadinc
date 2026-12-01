#!/bin/sh
# usage: run_probe.sh <name> <bundle-rel-dir> <module> <sed-expr> [libs...]
# copies the bundle, applies sed to the module, runs dcalc --beyond-release; survey probe only
n=$1; d=$2; m=$3; s=$4; shift 4
S=$(cd "$(dirname "$0")" && pwd); R=$(cd "$S/../../../.." && pwd); E=$R/docs/e0/docs; W=${PROBE_WORK:-$S/work}
rm -rf $W/probe/$n; O=${PROBE_OUT:-$S/probes}; mkdir -p $W/probe/$n $O; cp -r $E/$d/. $W/probe/$n/
for f in $m ${PROBE_EDIT_ALSO:-}; do sed -i "$s" $W/probe/$n/$f; done
cd $W/probe/$n && timeout 300 $R/build/dcalc/dcalc --beyond-release $m "$@" > $O/$n.out 2>&1; echo "rc=$?" >> $O/$n.out
