#!/bin/sh
# usage: run_probe.sh <name> <bundle-rel-dir> <module> <sed-expr> [libs...]
# copies the bundle, applies sed to the module, runs dcalc --beyond-release; survey probe only
n=$1; d=$2; m=$3; s=$4; shift 4
S=$(cd "$(dirname "$0")" && pwd); R=$(cd "$S/../../../.." && pwd); E=$R/docs/e0/docs; W=${PROBE_WORK:-$S/work}
rm -rf $W/probe/$n; mkdir -p $W/probe/$n $S/probes; cp -r $E/$d/. $W/probe/$n/
sed -i "$s" $W/probe/$n/$m
cd $W/probe/$n && timeout 300 $R/build/dcalc/dcalc --beyond-release $m "$@" > $S/probes/$n.out 2>&1; echo "rc=$?" >> $S/probes/$n.out
