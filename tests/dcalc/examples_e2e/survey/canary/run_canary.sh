#!/bin/sh
# WX-SURVEY review 3, finding 1 canary: the same identity map on a (BitVector 2) (All) carrier and on an Enum carrier.
# Expected: bv_carrier -> Unsupported "Representation Rid is outside the M0 fragment" (x2); enum_carrier -> Checked (x2).
S=$(cd "$(dirname "$0")" && pwd); R=$(cd "$S/../../../../.." && pwd)
for f in bv_carrier enum_carrier; do echo "== $f"; "$R/build/dcalc/dcalc" --beyond-release "$S/$f.metta" 2>&1 | grep -o '(Status [A-Za-z]*)\|(Reason "[^"]*")'; done
