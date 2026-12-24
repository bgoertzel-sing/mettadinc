. /hive/protomega/work/cetta-toolchain/env.sh
. /hive/protomega/work/mg-lowering/pb/exports.sh
export PATH=/hive/protomega/work/mg-lowering/pb/shim:/hive/protomega/work/omega-collapse/bin:$PATH
export TMPDIR=/hive/protomega/work/mg-pairs/tmp
M=/hive/protomega/work/mg-pairs
cd $M/wt || exit 1
h=$(git rev-parse HEAD); echo "HEAD $h"
[ "$h" = 26b316c7b5fd2a239ed9c74ed6ef88d4ea357be8 ] || { echo "wrong HEAD, not starting"; exit 1; }
echo "status:"; git status --porcelain
sha256sum -c $M/dcalc_26b316c7.sha256.abs || { echo "binary changed, not starting"; exit 1; }
echo "limit 5400 s; start $(date -u +%H:%M:%S) load $(cat /proc/loadavg)"
python3 tools/dcalc_res.py wx_until_gates_alone_5400 "python3 $M/until_5400.py > $M/until_5400_26b316c7.out"
echo "rc=$?"
echo "end $(date -u +%H:%M:%S) load $(cat /proc/loadavg)"
grep -c '^PASS' $M/until_5400_26b316c7.out; grep -v '^PASS' $M/until_5400_26b316c7.out
sha256sum -c $M/dcalc_26b316c7.sha256.abs
