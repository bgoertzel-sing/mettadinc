/* T-LS-MOTIVATION (beyond release only): a small interface to the dcalc-lra procedure of ops_stats.c
 * (exact Fourier-Motzkin over DcQ with Bool/symbol splitting; no floating point), used by the symbolic
 * CheckBlockPartition (ops_symbp.c) and CheckImplementation (ops_symimpl.c) paths.  docs/LS_MOTIVATION.md */
#ifndef DC_OPS_LRA_H
#define DC_OPS_LRA_H
#include "sexp.h"
#include "qrat.h"

typedef struct LraCtx LraCtx;   /* one module source, its term pool and the variables of the current obligation */
typedef struct T LraT;          /* a term: rational, Bool, symbol or tuple */

LraCtx *lra_new(const Sx *all, const Sx *mod);
void lra_free(LraCtx *c);
int lra_bad(const LraCtx *c);              /* 0 ok, 1 Unsupported, 2 InvalidInput, 3 limit (Unknown) */
const char *lra_err(const LraCtx *c);
void lra_clear_limit(LraCtx *c);           /* forget a limit (bad 3) after it was recorded */
void lra_fail(LraCtx *c, int kind, const char *msg);
void lra_reset_vars(LraCtx *c);            /* start a new obligation */

const Sx *lra_decl(LraCtx *c, const char *head, const char *name);   /* resolved from the requesting module */
const Sx *lra_modof(LraCtx *c, const Sx *d);                         /* the module declaring d */
/* Action / Observe entries of a machine, following Like and ActionsOf as step 15 does: ent[i], owner module om[i] */
int lra_entries(LraCtx *c, const char *mach, const char *kind, const Sx **ent, const Sx **om, int max);

LraT *lra_fresh(LraCtx *c, const Sx *mod, const char *carrier, const char *label);
LraT *lra_member(LraCtx *c, const Sx *mod, const char *carrier, LraT *t);
/* apply map expression mp (a name or (map p ..)), read in module mod, to arg; nb variables bound (names[i] -> vals[i]) */
LraT *lra_call(LraCtx *c, const Sx *mod, const Sx *mp, const char **names, LraT **vals, int nb, LraT *arg);
/* evaluate a ground expression (a Const value, a literal) in module mod */
LraT *lra_eval(LraCtx *c, const Sx *mod, const Sx *x);

LraT *lra_eval_env(LraCtx *c, const Sx *mod, const Sx *x, const char **names, LraT **vals, int nb);   /* x with bound variables */
LraT *lra_neq(LraCtx *c, LraT *a, LraT *b);
Sx *lra_model_values(LraCtx *c);            /* (Values (name value) ..) of the last model */
LraT *lra_bool(LraCtx *c, int b);
LraT *lra_num(LraCtx *c, DcQ q);
LraT *lra_not(LraCtx *c, LraT *a);
LraT *lra_and(LraCtx *c, LraT *a, LraT *b);
LraT *lra_or(LraCtx *c, LraT *a, LraT *b);
LraT *lra_eq(LraCtx *c, LraT *a, LraT *b);
LraT *lra_le(LraCtx *c, LraT *a, LraT *b);
LraT *lra_lt(LraCtx *c, LraT *a, LraT *b);
LraT *lra_add(LraCtx *c, LraT *a, LraT *b);
LraT *lra_sub(LraCtx *c, LraT *a, LraT *b);
LraT *lra_mulc(LraCtx *c, DcQ k, LraT *a);
LraT *lra_max(LraCtx *c, LraT *a, LraT *b);
LraT *lra_min(LraCtx *c, LraT *a, LraT *b);
LraT *lra_ite(LraCtx *c, LraT *cond, LraT *a, LraT *b);
LraT *lra_tuple(LraCtx *c, LraT **v, int n);

int lra_is_rat(const LraT *t);             /* sort rational */
int lra_is_tuple(const LraT *t);
int lra_width(const LraT *t);              /* tuple width, else 0 */
LraT *lra_get(const LraT *t, int i);       /* tuple component */
int lra_ground_bool(const LraT *t, int *b);   /* 1 if a Bool constant */
int lra_ground_num(const LraT *t, DcQ *q);    /* 1 if a rational constant */
int lra_ground(const LraT *t);             /* 1 if no variable occurs */
Sx *lra_value_sx(const LraT *t);           /* a ground value as an s-expression (rationals as p/q, Tuple), NULL if not ground */
int lra_same(const LraT *a, const LraT *b);   /* ground values equal */

/* decide F: 1 satisfiable (model kept and replayed by substitution), 0 unsatisfiable, -1 limit or error */
int lra_decide(LraCtx *c, LraT *F);
LraT *lra_model_value(LraCtx *c, LraT *t);  /* t under the last model (ground) */
/* the request paths built on it, called from dc_req_for_symbolic (ops_stats.c) when the release answer is the
 * Families refusal of For over a non-symbol carrier; NULL keeps the caller's answer */
Sx *dc_req_sym_partition(const Sx *all, const Sx *mod, const char *mn, const Sx *req);   /* ops_symbp.c */
Sx *dc_req_sym_impl(const Sx *all, const Sx *mod, const char *mn, const Sx *req);        /* ops_symimpl.c */
#endif
