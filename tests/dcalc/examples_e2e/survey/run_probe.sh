#!/bin/sh
# usage: run_probe.sh <name> <bundle-rel-dir> <module> <sed-expr> [libs...]
# copies the bundle, applies sed to the module, runs dcalc --beyond-release; survey probe only
n=$1; d=$2; m=$3; s=$4; shift 4
W=/hive/protomega2/work/tmp/wxs; E=$W/wt/docs/e0/docs
rm -rf $W/probe/$n; mkdir -p $W/probe/$n; cp -r $E/$d/. $W/probe/$n/
sed -i "$s" $W/probe/$n/$m
cd $W/probe/$n && timeout 300 $W/wt/build/dcalc/dcalc --beyond-release $m "$@" > $W/probe/$n.out 2>&1; echo "rc=$?" >> $W/probe/$n.out
