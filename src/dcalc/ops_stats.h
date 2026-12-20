#ifndef DCALC_OPS_STATS_H
#define DCALC_OPS_STATS_H
#include "sexp.h"
/* T-STATS (beyond release): CheckStatistic on the module source (Imports already inlined
 * when mod comes from the M6 inliner).  Returns a (Result ..) form.  docs/STATISTICS.md */
Sx *dc_req_statistic(const Sx *all, const Sx *mod, const char *mn, const Sx *req);
/* T-FOR-NONSYM (beyond release): CheckNow / CheckUpdates on a machine with (For $v C) over a
 * non-symbol carrier, decided symbolically; any other request gets a precise Unsupported.
 * NULL: not applicable (keep the caller's answer).  docs/FOR_SYMBOLIC.md */
Sx *dc_req_for_symbolic(const Sx *all, const Sx *mod, const char *mn, const Sx *req);
#endif
