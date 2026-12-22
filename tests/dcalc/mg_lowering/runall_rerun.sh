#!/bin/sh
. /hive/protomega/work/cetta-toolchain/env.sh
export PATH=/hive/protomega/work/omega-collapse/bin:$PATH
cd /hive/protomega/work/mg-lowering/wt
. tests/dcalc/mg_lowering/runall_full.env
ulimit -v unlimited
export TMPDIR=/hive/protomega/work/mg-lowering/scratch/tmp; mkdir -p $TMPDIR
echo "start $(date -u '+%F %T') HEAD=$(git rev-parse HEAD)"
sh tools/dcalc-run-all.sh; echo "exit=$? end $(date -u '+%F %T')"
