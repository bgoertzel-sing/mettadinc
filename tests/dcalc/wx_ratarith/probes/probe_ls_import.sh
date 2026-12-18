#!/bin/sh
# WX-RATARITH step 4: the cause after "Import name clash" for ls rows 21-24, exposed on an EDITED COPY (survey-style probe:
# answers from it are NOT valid, they only expose the next cause).  The copy renames, inside LiveArbitration only
# (live_memory.metta lines 280-342), every name that the imported ClaimArbitration machines also use, by an L prefix.
# usage: sh probes/probe_ls_import.sh [DCALC] [OUTDIR]   (default: build/dcalc/dcalc, probes/)
H=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$H/../../../.." && pwd)
DC=${1:-$ROOT/build/dcalc/dcalc}; O=${2:-$H}
V=$ROOT/docs/e0/docs/05_live_memory_part2/validation_bundle
W=$(mktemp -d); cp $V/*.metta $W/
(cd $W && python3 $H/ren_live_arbitration.py $V/live_memory.metta Claim,unlawful-weighted,unlawful-norm-first,throughput,verify-first,forbidden,weighted,permitted,norm-first,apply-move,act-weighted,act-norm-first,confident,pressing,unit,Unit,Flag,Rat,evidence,pressure,classes \
  && sed -i 's/(LRat \([0-9]\)/(Rat \1/g' live_memory.metta)
(cd $W && timeout 300 $DC --beyond-release live_memory.metta memory_goals.metta > $O/ls_import_renamed.out 2>&1; echo "rc=$?" >> $O/ls_import_renamed.out)
rm -rf $W
sed -n 21,24p $O/ls_import_renamed.out
