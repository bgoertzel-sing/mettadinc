#ifndef DCALC_OPS_STATS_H
#define DCALC_OPS_STATS_H
#include "sexp.h"
/* T-STATS (beyond release): CheckStatistic on the module source (Imports already inlined
 * when mod comes from the M6 inliner).  Returns a (Result ..) form.  docs/STATISTICS.md */
Sx *dc_req_statistic(const Sx *all, const Sx *mod, const char *mn, const Sx *req);
#endif
