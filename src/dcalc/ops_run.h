/* Run context: memoised Derive results, derived machine views and arrows. */
#ifndef DCALC_OPS_RUN_H
#define DCALC_OPS_RUN_H
#include "rat.h"
#include "ops_internal.h"

#define DC_MAX_DERIVE 32

struct DcRun {
    DcModule *m;
    Sx *memo[DC_MAX_DERIVE];        /* result envelope of Derive i */
    int busy[DC_MAX_DERIVE];        /* cycle guard */
    int has_view[DC_MAX_DERIVE];    /* Derive i produced a quotient machine */
    DcView view[DC_MAX_DERIVE];
    int arrow_kind[DC_MAX_DERIVE];  /* 0 none, 1 abstraction arrow, 2 checked map, 3 composed */
    DcArrow arrow[DC_MAX_DERIVE];
};

/* Evaluate Derive slot once (memoised); returns the borrowed envelope. */
const Sx *dc_run_derive(DcRun *r, int slot);
int dc_declared_unsupported(const DcModule *m, const char *name);
Sx *dc_claim_of(const Sx *q, const char *equality);
Sx *dc_req_measure_now(DcRun *r, const Sx *q);
Sx *dc_req_check_updates(DcRun *r, const Sx *q);
Sx *dc_req_check_now(DcRun *r, const Sx *q);
Sx *dc_req_induce_exact(DcRun *r, const Sx *q, int derive_slot);
Sx *dc_req_check_abs(DcRun *r, const Sx *q, int derive_slot);
Sx *dc_req_then(DcRun *r, const Sx *q, int derive_slot);
/* M2 graded requests (ops_graded.c). */
int dc_repr_graded(const DcModule *m, int ri);
Sx *dc_req_graded(DcRun *r, const Sx *q, const char *head);
Sx *dc_req_beh_tol(DcRun *r, const Sx *q);
Sx *dc_req_minimize(DcRun *r, const Sx *q, int slot);
Sx *dc_req_induce_graded(DcRun *r, const Sx *q, int slot);
/* M2 crisp layer (ops_refine.c). */
int dc_refine_stable(const DcView *v, int *cls);
Sx *dc_blocks_sx(const DcCarrier *S, size_t n, const int *cls, const char *head);
Sx *dc_req_refine(DcRun *r, const Sx *q, int slot);
Sx *dc_req_same_partition(DcRun *r, const Sx *q);
/* M2 frontier (ops_weakest.c). */
Sx *dc_req_weakest(DcRun *r, const Sx *q, int slot);
Sx *dc_weakest_codes(DcRun *r, const Sx *q, int slot, int mi, DcRat bound, DcRat g, const char *gtxt, int law, const char *fam);   /* T-EX1-FEWEST (ops_codes.c) */
Sx *dc_req_induce_approx(DcRun *r, const Sx *q, int slot);
int dc_sym_min_cover(int n, const unsigned char *wi, int *cen, int *k, char *dg, int *nv, size_t *ncl, char *why, size_t ws);   /* T-EX1-WEAKEST (ops_sym.c) */
Sx *dc_sym_cover_proof_form(const char *dg);
int dc_sym_backend_ready(char *why, size_t ws);
int dc_sym_color_model(int n, const unsigned char *cf, const int *clq, int nc, int k, int *col, char *dg, int *nv, size_t *ncl, char *why, size_t ws);
int dc_sym_solver_only(void);
int dc_sym_solver_conditional(Sx *res, const char *dg);   /* T-EX1-FEWEST (ops_sym.c) */
int dc_sym_color_refute(int n, const unsigned char *cf, const int *clq, int nc, int k, char *dg, int *nv, size_t *ncl, char *why, size_t ws);
/* M2 GradedKernels (ops_kernels.c). */
Sx *dc_req_kernels(DcRun *r, const Sx *q, const char *head, int slot);
/* M3: requests on a (Carriers Symbolic) module (ops_sym.c) */
Sx *dc_req_sym(DcRun *r, const Sx *q, const char *head, int slot);
Sx *dc_req_table_partition(DcRun *r, const Sx *q);   /* T-TABLE-SYMREQ (ops_bpart.c), beyond release only */
Sx *dc_req_table_interp(DcRun *r, const Sx *q);      /* T-CHECKINTERP (ops_interp.c), beyond release only */
/* M4 (opt-in only): requests on a Dynamics Stochastic module (stoch.c) */
Sx *dc_req_stoch(DcRun *r, const Sx *q, const char *head, int slot);
Sx *dc_req_nondet(DcRun *r, const Sx *q, const char *head, int slot);   /* M5 opt-in: ops_nondet.c */
Sx *dc_req_contracts(DcRun *r, const Sx *q, const char *h);   /* M6 opt-in: ops_contracts.c */
Sx *dc_req_hives(DcRun *r, const Sx *q, const char *h);   /* M6 opt-in: ops_hives.c */
Sx *dc_req_m7_snapshot(DcRun *r, const Sx *q, const char *h);   /* M7 Z01 opt-in: ops_m7_snapshot.c */
Sx *dc_req_m7(DcRun *r, const Sx *q, const char *h);   /* M7 opt-in: ops_m7.c (NULL = not an M7 request) */
Sx *dc_req_m7_arith(DcRun *r, const Sx *q, const char *h);   /* M7 Discovery opt-in: ops_m7_arith.c (NULL = not handled) */
Sx *dc_req_transfers(DcRun *r, const Sx *q, const char *h);   /* M6 opt-in: ops_transfers.c */
int dc_kernel_of(const DcModule *m, const Sx *req, const char **names, int *cars, int *nvs, int *nm, signed char H[64][64], char *why, size_t wn);   /* M6: derived kernel hive */
/* M4-estimates (ops_est.c): EstimateRate over a frozen Stream; Estimated, never Checked. */
Sx *dc_req_estimates(DcRun *r, const Sx *q, const char *head);
Sx *dc_req_separated(DcRun *run, const Sx *q);   /* review 1 F3 */
Sx *dc_req_monitors(DcRun *r, const Sx *q, const char *head);   /* library Monitors: CheckMonitor, Detect (ops_mon.c) */
#endif
