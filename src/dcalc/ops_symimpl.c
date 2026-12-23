/* T-LS-MOTIVATION (worked examples step 21, beyond release only): graded CheckImplementation over real states.
 * (Implementation I (Ideal f) (Actual g) (Audit A) (InputDistance D) (OutputDistance E) [(Pairs P)]) and the request
 * (CheckImplementation I (Grade L eta)).  The claim, W04 l.434 and l.3745-3750, is: for every ordered pair (xh, x) of A
 * accepted by P, E(g(xh), f(x)) <= L D(xh, x) + eta.  Its negation is ONE dcalc-lra query over symbolic xh, x:
 *   xh, x in A, P((Tuple xh x)), and L D(xh, x) + eta < E(g(xh), f(x)).
 * Distances are terms, never enumerations: OneMinusAbsoluteDifference min(1, |p - q|), with |p - q| = Max(p - q, q - p); (Pullback h T)
 * T's distance of h(p), h(q); (Meet T1 ..) the Max; Trivial 0; Discrete If (Eq p q) 0 1.  The supremum over all real
 * states is decided, never estimated from samples.  Unsat: Conditional on (TrustedBackend dcalc-lra ..); a model:
 * Refuted with the pair, replayed by substitution (lra_decide).  This path is separate from the table engine's
 * CheckImplementation (ops_contracts.c).  docs/LS_MOTIVATION.md */
#include "ops_lra.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const Sx *kid(const Sx *x, const char *h) {
    if (!x || x->kind != SX_LIST) return NULL;
    for (size_t i = 2; i < x->n; i++) if (sx_head_is(x->items[i], h)) return x->items[i];
    return NULL;
}
static const char *ksym(const Sx *d, const char *h) { const Sx *k = kid(d, h); return k && k->n == 2 && k->items[1]->kind == SX_SYM ? k->items[1]->text : NULL; }
static Sx *L2(const char *h, Sx *a) { Sx *l = sx_list(); sx_push(l, sx_sym(h)); if (a) sx_push(l, a); return l; }
static Sx *result(const char *status, const char *mn, const char *reason) {
    Sx *l = L2("Result", L2("Status", sx_sym(status)));
    sx_push(l, L2("Binding", L2("Module", sx_sym(mn))));
    if (reason) sx_push(l, L2("Reason", sx_str(reason)));
    return l;
}
static Sx *bad_result(LraCtx *c, const char *mn, const char *what) {
    char r[520]; snprintf(r, sizeof r, "%s: %s", what, lra_err(c));
    int b = lra_bad(c);
    return result(b == 2 ? "InvalidInput" : b == 3 ? "Unknown" : "Unsupported", mn, r);
}

/* the distance of p and q under tolerance form tf (a Tolerance name or an inline form), read in module mod */
static LraT *dist(LraCtx *c, const Sx *mod, const Sx *tf, LraT *p, LraT *q, int depth) {
    DcQ zero = { 0, 1, NULL }, one = { 1, 1, NULL };
    if (depth > 16) { lra_fail(c, 1, "a chain of more than 16 Tolerance references (or a cycle)"); return lra_num(c, zero); }
    if (tf->kind == SX_SYM) {
        const Sx *td = lra_decl(c, "Tolerance", tf->text);
        if (!td) { char m[160]; snprintf(m, sizeof m, "unknown tolerance %.60s", tf->text); lra_fail(c, 2, m); return lra_num(c, zero); }
        const Sx *f = NULL;
        for (size_t i = 2; i < td->n; i++) if (!sx_head_is(td->items[i], "On")) { f = td->items[i]; break; }
        if (!f) { lra_fail(c, 2, "a Tolerance without a form"); return lra_num(c, zero); }
        return dist(c, lra_modof(c, td), f, p, q, depth + 1);
    }
    if (tf->kind != SX_LIST || !tf->n || tf->items[0]->kind != SX_SYM) { lra_fail(c, 2, "a malformed Tolerance form"); return lra_num(c, zero); }
    const char *h = tf->items[0]->text;
    if (!strcmp(h, "OneMinusAbsoluteDifference") && tf->n == 1) {
        if (!lra_is_rat(p) || !lra_is_rat(q)) { lra_fail(c, 2, "OneMinusAbsoluteDifference on a value that is not rational"); return lra_num(c, zero); }
        return lra_min(c, lra_num(c, one), lra_max(c, lra_sub(c, p, q), lra_sub(c, q, p))); }   /* 1 - max(0, 1 - |p - q|), as ls_eval.py tol_body */
    if (!strcmp(h, "Trivial") && tf->n == 1) return lra_num(c, zero);
    if (!strcmp(h, "Discrete") && tf->n == 1) return lra_ite(c, lra_eq(c, p, q), lra_num(c, zero), lra_num(c, one));
    if (!strcmp(h, "Pullback") && tf->n == 3) {
        LraT *hp = lra_call(c, mod, tf->items[1], NULL, NULL, 0, p), *hq = lra_call(c, mod, tf->items[1], NULL, NULL, 0, q);
        return dist(c, mod, tf->items[2], hp, hq, depth + 1); }
    if (!strcmp(h, "Meet") && tf->n >= 2) {
        LraT *r = dist(c, mod, tf->items[1], p, q, depth + 1);
        for (size_t i = 2; i < tf->n; i++) r = lra_max(c, r, dist(c, mod, tf->items[i], p, q, depth + 1));
        return r; }
    char m[300]; snprintf(m, sizeof m, "the distance %.60s is not built (OneMinusAbsoluteDifference, Pullback, Meet, Trivial, Discrete are; docs/LS_MOTIVATION.md)", h);
    lra_fail(c, 1, m); return lra_num(c, zero);
}
static int grade_num(LraCtx *c, const Sx *mod, const Sx *x, DcQ *q) {
    LraT *t = lra_eval(c, mod, x);
    return !lra_bad(c) && lra_ground_num(t, q) && dc_q_sign(*q) >= 0;
}

Sx *dc_req_sym_impl(const Sx *all, const Sx *mod, const char *mn, const Sx *req) {
    if (req->n != 3 || req->items[1]->kind != SX_SYM || !sx_head_is(req->items[2], "Grade") || req->items[2]->n != 3)
        return result("InvalidInput", mn, "CheckImplementation: expected (CheckImplementation Implementation (Grade L eta))");
    LraCtx *c = lra_new(all, mod); if (!c) return result("Unsupported", mn, "CheckImplementation: out of memory");
    const char *in = req->items[1]->text; Sx *res = NULL; char r[600];
    const Sx *id = lra_decl(c, "Implementation", in);
    if (!id) { lra_free(c); return NULL; }   /* not an Implementation: keep the release path's answer */
    const Sx *im = lra_modof(c, id);
    const char *fi = ksym(id, "Ideal"), *fa = ksym(id, "Actual"), *au = ksym(id, "Audit"), *din = ksym(id, "InputDistance"), *dout = ksym(id, "OutputDistance");
    const Sx *pairs = kid(id, "Pairs");
    if (!fi || !fa || !au || !din || !dout || (pairs && (pairs->n != 2 || pairs->items[1]->kind != SX_SYM))) {
        snprintf(r, sizeof r, "Implementation %s: needs (Ideal map) (Actual map) (Audit carrier) (InputDistance tol) (OutputDistance tol) and optionally (Pairs map)", in);
        lra_free(c); return result("InvalidInput", mn, r); }
    for (size_t j = 2; j < id->n; j++) { const Sx *f = id->items[j];
        if (!(sx_head_is(f, "Ideal") || sx_head_is(f, "Actual") || sx_head_is(f, "Audit") || sx_head_is(f, "InputDistance") || sx_head_is(f, "OutputDistance") || sx_head_is(f, "Pairs"))) {
            snprintf(r, sizeof r, "symbolic CheckImplementation: an Implementation field other than Ideal, Actual, Audit, InputDistance, OutputDistance and Pairs is not built (ours, docs/LS_MOTIVATION.md)");
            lra_free(c); return result("Unsupported", mn, r); } }
    DcQ L, eta;
    if (!grade_num(c, mod, req->items[2]->items[1], &L) || !grade_num(c, mod, req->items[2]->items[2], &eta)) {
        lra_free(c); return result("Unsupported", mn, "symbolic CheckImplementation: the Grade's L and eta must be rational constants >= 0 (ours, docs/LS_MOTIVATION.md)"); }
    Sx sfa = { .kind = SX_SYM, .text = (char *)fa }, sfi = { .kind = SX_SYM, .text = (char *)fi },
       sdo = { .kind = SX_SYM, .text = (char *)dout }, sdi = { .kind = SX_SYM, .text = (char *)din };
    lra_reset_vars(c);
    LraT *xh = lra_fresh(c, im, au, "xh"), *x = lra_fresh(c, im, au, "x");
    if (lra_bad(c)) { res = bad_result(c, mn, "symbolic CheckImplementation"); lra_free(c); return res; }
    LraT *dom = lra_and(c, lra_member(c, im, au, xh), lra_member(c, im, au, x));
    if (pairs) { LraT *pv[2] = { xh, x }; dom = lra_and(c, dom, lra_call(c, im, pairs->items[1], NULL, NULL, 0, lra_tuple(c, pv, 2))); }
    LraT *gx = lra_call(c, im, &sfa, NULL, NULL, 0, xh), *fx = lra_call(c, im, &sfi, NULL, NULL, 0, x);
    LraT *E = dist(c, im, &sdo, gx, fx, 0), *D = dist(c, im, &sdi, xh, x, 0);
    LraT *bound = lra_add(c, lra_mulc(c, L, D), lra_num(c, eta));
    LraT *F = lra_and(c, dom, lra_lt(c, bound, E));
    if (lra_bad(c)) { res = bad_result(c, mn, "symbolic CheckImplementation"); lra_free(c); return res; }
    int rc = lra_decide(c, F);
    const char *st = rc == 1 ? "Refuted" : rc == 0 ? "Conditional" : "Unknown";
    if (rc < 0 && lra_bad(c) && lra_bad(c) != 3) { res = bad_result(c, mn, "symbolic CheckImplementation"); lra_free(c); return res; }
    res = result(st, mn, NULL); Sx *b = sx_find(res, "Binding", 1);
    sx_push(b, L2("Subject", sx_sym(in))); sx_push(b, L2("Request", sx_sym("CheckImplementation"))); sx_push(b, L2("Method", sx_sym("SymbolicGrade")));
    { Sx *ob = L2("Obligations", NULL), *e = sx_list(); sx_push(e, sx_str("grade")); sx_push(e, sx_sym(rc == 0 ? "Unsat" : rc == 1 ? "Sat" : "Unknown")); sx_push(ob, e); sx_push(res, ob); }
    if (rc == 1) {
        Sx *w = L2("Witness", L2("Obligation", sx_str("grade"))), *v = L2("Values", NULL);
        const char *nm[6] = { "xh", "x", "actual", "ideal", "output-distance", "input-distance" }; LraT *tv[6] = { xh, x, gx, fx, E, D };
        for (int i = 0; i < 6; i++) { Sx *e = sx_list(); sx_push(e, sx_str(nm[i])); Sx *val = lra_value_sx(lra_model_value(c, tv[i])); sx_push(e, val ? val : sx_sym("?")); sx_push(v, e); }
        sx_push(w, v); sx_push(res, w);
        Sx *as = L2("Assurance", L2("Ground", sx_sym("Witness"))); sx_push(as, L2("Replayed", sx_sym("True"))); sx_push(res, as);
        sx_push(res, L2("Reason", sx_str("obligation grade fails: an audited pair whose output distance exceeds L times its input distance plus eta; the witness was replayed by evaluation")));
    } else if (rc == 0) {
        Sx *a = L2("Assumptions", NULL), *tb = L2("TrustedBackend", sx_sym("dcalc-lra"));
        sx_push(tb, sx_sym("stats-1")); sx_push(tb, sx_sym("FourierMotzkin")); sx_push(a, tb); sx_push(res, a);
        Sx *as = L2("Assurance", L2("Ground", sx_sym("TrustedBackend"))); sx_push(as, L2("Replayed", sx_sym("False"))); sx_push(res, as);
        sx_push(res, L2("Reason", sx_str("1 obligation over every audited pair of real states, its negation unsatisfiable by dcalc-lra (exact Fourier-Motzkin, not proof-checked)")));
    } else {
        snprintf(r, sizeof r, "the obligation reached a limit of the decision procedure: %s", lra_err(c)[0] ? lra_err(c) : "limit");
        sx_push(res, L2("Reason", sx_str(r)));
    }
    lra_free(c);
    return res;
}
