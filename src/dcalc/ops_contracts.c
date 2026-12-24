#include "ops_internal.h"
#include "ops_run.h"
#include "binding.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* M6 (opt-in, beyond release only): affine contracts, spec section 9.
 * (Implementation I (Ideal f) (Actual f-hat) (Audit X) (InputDistance D) (OutputDistance E)) is read from
 * m->source.  (CheckImplementation I (Grade L eta)) is Checked iff for every ordered audited pair (xh, x)
 * E(f-hat(xh), f(x)) <= L * D(xh, x) + eta, else Refuted with the violating pair.  (ThenContracts P Q)
 * composes two Checked CheckImplementation premises by Proposition 9.1: grade (Lq Lp, Lq etap + etaq),
 * after the binding check (P's output distance is Q's input distance and every value P's Ideal and
 * Actual produce on its audit set lies in Q's audit carrier).  Only OneMinusAbsoluteDifference
 * distances are evaluated here; other distances answer Unsupported. */
static Sx *rsx(DcRat r) { return dc_form("Rat", dc_int((long)r.n), dc_int((long)r.d), NULL); }
static const Sx *kid(const Sx *x, const char *h) {
    if (!x || x->kind != SX_LIST) return NULL;
    for (size_t i = 1; i < x->n; i++) if (sx_head_is(x->items[i], h)) return x->items[i];
    return NULL;
}
static const char *ct_sym(const Sx *d, const char *h) { const Sx *k = kid(d, h); return k && k->n == 2 && k->items[1]->kind == SX_SYM ? k->items[1]->text : NULL; }
typedef struct { const char *name; int ideal, actual, audit, tin, tout, rid_unmeasured, isub, asub; const char *fork, *fork_mach, *fork_label; const char *pairs; } CtImpl;   /* rid_unmeasured: the Fork it is Over has Shared Unmeasured (M6-rest merge model) */
/* M6: distance between two carrier values under a tolerance: Trivial 0, Discrete 0/1 by structure,
 * OneMinusAbsoluteDifference |p - q| on rational values. Returns nonzero if not evaluable. */
static int ct_tol_ok(DcTolKind k) { return k == DC_TOL_TRIVIAL || k == DC_TOL_DISCRETE || k == DC_TOL_ONE_MINUS_ABS || k == DC_TOL_MEET; }   /* T-BVTABLE: Meet (beyond release) */
static int ct_dist(const DcModule *m, int tol, const Sx *x, const Sx *y, DcRat *d, int *ovf) {
    DcRat a, b; d->n = 0; d->d = 1;
    if (!x || !y) return 1;
    switch (m->tol[tol].kind) {
    case DC_TOL_TRIVIAL: return 0;
    case DC_TOL_DISCRETE: if (!sx_equal(x, y)) d->n = 1; return 0;
    case DC_TOL_ONE_MINUS_ABS: if (dc_sx_rat(x, &a) || dc_sx_rat(y, &b)) return 1; *d = dc_rat_min((DcRat){1, 1}, dc_rat_abs(dc_rat_sub(a, b, ovf))); return 0;  /* spec l.686-694: min(1, |p - q|) */
    case DC_TOL_MEET: {   /* T-BVTABLE (ours): the tabulated distance of the two values' elements of the On carrier */
        const DcCarrier *C = &m->car[m->tol[tol].on]; int i = dc_carrier_index(C, x), j = dc_carrier_index(C, y);
        if (i < 0 || j < 0) return 1;
        *d = m->tol[tol].table[(size_t)i * C->n + j]; return 0; }
    default: return 1;
    }
}
static const Sx *ct_el(const DcModule *m, int car, int i) { return i < 0 || (size_t)i >= m->car[car].n ? NULL : m->car[car].elems[i]; }
static Sx *ct_show(const Sx *x) { DcRat q; return dc_sx_rat(x, &q) ? sx_copy(x) : rsx(q); }
/* M6: an Ideal/Actual map may come from a carrier other than Audit if both carriers list the same
 * elements in the same order (e.g. an inline (Product P P) source and a declared Carrier PP (Product P P)),
 * so table indices coincide. */
static int ct_same_car(const DcModule *m, int a, int b) {
    if (a == b) return 1;
    if (a < 0 || b < 0 || m->car[a].n != m->car[b].n) return 0;
    for (size_t i = 0; i < m->car[a].n; i++) if (!sx_equal(m->car[a].elems[i], m->car[b].elems[i])) return 0;
    return 1;
}
static int ct_sub_of(const DcModule *m, int from, int audit) { const DcCarrier *A = &m->car[audit]; return A->reach_parent && A->sub_idx && ct_same_car(m, from, A->reach_parent - 1); }
static int ct_load(const DcModule *m, const char *name, CtImpl *c, char *why, size_t wn) {
    const Sx *d = NULL;
    for (size_t i = 2; m->source && i < m->source->n; i++)
        if (sx_head_is(m->source->items[i], "Implementation") && m->source->items[i]->n >= 2 && sx_is_sym(m->source->items[i]->items[1], name)) { d = m->source->items[i]; break; }
    if (!d) { snprintf(why, wn, "names no declared Implementation (%s)", name); return -1; }
    const char *ia = ct_sym(d, "Ideal"), *aa = ct_sym(d, "Actual"), *au = ct_sym(d, "Audit"), *di = ct_sym(d, "InputDistance"), *dout = ct_sym(d, "OutputDistance");
    if (!ia || !aa || !au || !di || !dout) { snprintf(why, wn, "Implementation %s needs Ideal, Actual, Audit, InputDistance and OutputDistance", name); return -1; }
    /* MG-PAIRS (t-2026-12-22-mettadinc-wx-mg-pairs, ours; doc04 l.3745-3750, l.2218-2243): (Pairs P) restricts the
     * audit to the ordered pairs (xh, x) that the declared Map P (Cases or Body, From a Tuple of two audit values,
     * To Bool) accepts; ct_check reads P at (Tuple xh x) and audits only the pairs it maps to True.  See docs/MG-PAIRS.md. */
    c->pairs = NULL;
    if (kid(d, "Pairs")) {
        const char *pr = ct_sym(d, "Pairs"); const Sx *pd = NULL;
        if (!pr) { snprintf(why, wn, "Implementation %s: Pairs expects (Pairs Map)", name); return -1; }
        for (size_t k = 2; m->source && k < m->source->n; k++)
            if (sx_head_is(m->source->items[k], "Map") && m->source->items[k]->n >= 2 && sx_is_sym(m->source->items[k]->items[1], pr)) { pd = m->source->items[k]; break; }
        if (!pd) { snprintf(why, wn, "Implementation %s: (Pairs %s) names no declared Map", name, pr); return -1; }
        { const Sx *to = kid(pd, "To"); if (!to || to->n != 2 || !sx_is_sym(to->items[1], "Bool")) { snprintf(why, wn, "Implementation %s: Pairs Map %s must map To Bool", name, pr); return -1; } }
        if (!kid(pd, "Cases") && !kid(pd, "Body")) { snprintf(why, wn, "Implementation %s: Pairs Map %s needs Cases or Body", name, pr); return -1; }
        c->pairs = pr;
    }
    /* M6-rest merge model (ours, m6rest registry patch; replaces the M6 ReceiptIdentities flag).  Spec 3.4 and
     * Sec. 10.5 (l.2964-2967, 3018): reconciling forks needs a merge and a correspondence saying which distinctions
     * the forks share.  (Fork F (Of Machine) (Merge label) (Shared Measured|Unmeasured)) names a Merge port of a
     * machine (spec l.2976) and the status of the shared-distinction correspondence, with the KernelHive
     * Correspondence statuses.  An Implementation (Over F) is merge-dependent: with Shared Unmeasured it answers
     * Unknown; with Shared Measured it is evaluated exactly as without a fork. */
    if (kid(d, "ReceiptIdentities")) { snprintf(why, wn, "Implementation %s: ReceiptIdentities is replaced by the merge model; declare (Fork F (Of Machine) (Merge label) (Shared Measured|Unmeasured)) and (Over F)", name); return -1; }
    c->rid_unmeasured = 0; c->fork = NULL;
    { const char *ov = ct_sym(d, "Over");
      if (kid(d, "Over") && !ov) { snprintf(why, wn, "Implementation %s: Over expects (Over Fork)", name); return -1; }
      if (ov) {
          const Sx *f = NULL;
          for (size_t i = 2; m->source && i < m->source->n; i++)
              if (sx_head_is(m->source->items[i], "Fork") && m->source->items[i]->n >= 2 && sx_is_sym(m->source->items[i]->items[1], ov)) { f = m->source->items[i]; break; }
          if (!f) { snprintf(why, wn, "Implementation %s: Over names no declared Fork (%s)", name, ov); return -1; }
          const char *of = ct_sym(f, "Of"), *lab = ct_sym(f, "Merge"), *sh = ct_sym(f, "Shared");
          if (!of || !lab || !sh) { snprintf(why, wn, "Fork %s needs (Of Machine), (Merge label) and (Shared Measured|Unmeasured)", ov); return -1; }
          int mi = dc_find_machine(m, of);
          if (mi < 0) { snprintf(why, wn, "Fork %s: Of names no declared Machine (%s)", ov, of); return -1; }
          int found = 0;
          for (size_t k = 0; k < m->mach[mi].nmerge; k++) if (!strcmp(m->mach[mi].merge[k].label, lab)) found = 1;
          if (!found) { snprintf(why, wn, "Fork %s: Machine %s has no Merge port %s, so there is nothing to reconcile the forks", ov, of, lab); return -1; }
          if (strcmp(sh, "Measured") && strcmp(sh, "Unmeasured")) { snprintf(why, wn, "Fork %s: Shared must be Measured or Unmeasured", ov); return -1; }
          c->fork = ov; c->fork_mach = of; c->fork_label = lab; c->rid_unmeasured = !strcmp(sh, "Unmeasured");
      } }
    c->name = name; c->ideal = dc_find_map(m, ia); c->actual = dc_find_map(m, aa); c->audit = dc_find_carrier_wide(m, au); c->tin = dc_find_tol(m, di); c->tout = dc_find_tol(m, dout);
    if (c->ideal < 0 || c->actual < 0) {   /* lowering-unsupported: a Map declared in the source (or imported) that the table engine skipped is a fragment limit */
        int frag = 1; const char *nn[2] = { c->ideal < 0 ? ia : NULL, c->actual < 0 ? aa : NULL };
        for (int q = 0; q < 2; q++) if (nn[q] || (q == 0 ? c->ideal < 0 : c->actual < 0)) {
            int known = 0;
            for (size_t i = 2; nn[q] && m->source && i < m->source->n; i++) {
                const Sx *x = m->source->items[i];
                if (sx_head_is(x, "Import") || (sx_head_is(x, "Map") && x->n >= 2 && sx_is_sym(x->items[1], nn[q]))) { known = 1; break; }
            }
            if (!known) frag = 0;
        }
        if (frag) {   /* review 1 finding 3: name the form and the module's libraries */
            char ub[160]; const char *mn = c->ideal < 0 ? ia : aa;
            snprintf(why, wn, "Implementation %s: Ideal/Actual Map %s is declared or imported but outside the contract table engine fragment (libraries: %s)", name, mn ? mn : "?", dc_module_uses(m->source, ub, sizeof ub));
            return -2;
        }
        snprintf(why, wn, "Implementation %s: Ideal/Actual names no declared Map", name); return -1;
    }
    {   /* WX-GRADED FX-SKIP: an Audit Carrier or distance Tolerance that is declared but skipped by the
         * table engine (outside its fragment) is a fragment limit (Unsupported), not an input error. */
        const char *mis[3] = { c->audit < 0 ? au : NULL, c->tin < 0 ? di : NULL, c->tout < 0 ? dout : NULL };
        int any = 0, allskip = 1; const char *first = NULL;
        for (int q = 0; q < 3; q++) if ((q == 0 ? c->audit : q == 1 ? c->tin : c->tout) < 0) {
            any = 1; if (!mis[q] || !dc_is_skipped(m, mis[q])) allskip = 0; else if (!first) first = mis[q];
        }
        if (any && allskip) {
            snprintf(why, wn, "Implementation %s: Audit Carrier or distance Tolerance %s is declared but outside the contract table engine fragment", name, first ? first : "?");
            return -2;
        }
    }
    if (c->audit < 0) { snprintf(why, wn, "Implementation %s: Audit names no declared Carrier", name); return -1; }
    if (c->tin < 0 || c->tout < 0) { snprintf(why, wn, "Implementation %s: a distance names no declared Tolerance", name); return -1; }
    if (!ct_tol_ok(m->tol[c->tin].kind) || !ct_tol_ok(m->tol[c->tout].kind)) { snprintf(why, wn, "Implementation %s: only OneMinusAbsoluteDifference, Discrete and Trivial distances are evaluated", name); return -2; }
    /* T-BVTABLE (ours): an Audit carrier that is a Subset (or Reach) of the maps' From carrier audits the maps on its elements
     * (doc03 s3.10 CompactMergeSettled, Audit SettledForks = (Subset ForkPair same-old) with maps From ForkPair) */
    c->isub = !ct_same_car(m, m->map[c->ideal].from, c->audit) && ct_sub_of(m, m->map[c->ideal].from, c->audit);
    c->asub = !ct_same_car(m, m->map[c->actual].from, c->audit) && ct_sub_of(m, m->map[c->actual].from, c->audit);
    if ((!c->isub && !ct_same_car(m, m->map[c->ideal].from, c->audit)) || (!c->asub && !ct_same_car(m, m->map[c->actual].from, c->audit))) { snprintf(why, wn, "Implementation %s: Ideal and Actual must map from the Audit carrier", name); return -1; }
    return 0;
}
static int ct_val(const DcModule *m, int car, int i, DcRat *v) { return i < 0 || (size_t)i >= m->car[car].n || dc_sx_rat(m->car[car].elems[i], v); }
static int ct_out(const DcModule *m, int map, int i, DcRat *v) { const DcMap *f = &m->map[map]; return ct_val(m, f->to, f->table[i], v); }
static int ct_grade(const Sx *g, DcRat *L, DcRat *e) {
    return !sx_head_is(g, "Grade") || g->n != 3 || dc_sx_rat(g->items[1], L) || dc_sx_rat(g->items[2], e) || L->n < 0 || e->n < 0;
}
/* EX1-FORK (ours): 1 if every audited pair meets the bound, decided on image pairs; 0 if not decided here (the caller then audits
 * pair by pair, which also finds the witness).  Exact: under a Discrete or Trivial input distance d(x, y) takes one value on the
 * diagonal and one off it, and the output distance depends only on the images (f^(x), f(y)).  So the verdict of a pair depends only
 * on its images and on whether x = y.  Each diagonal pair, and each image pair that some x != y realises, is checked. */
static int ct_all_by_image(const DcModule *m, const CtImpl *c, DcRat L, DcRat eta) {
    size_t n = m->car[c->audit].n; const DcMap *fa = &m->map[c->actual], *fi = &m->map[c->ideal];
    size_t na = m->car[fa->to].n, ni = m->car[fi->to].n; DcTolKind k = m->tol[c->tin].kind;
    if (c->pairs || n < 2 || (k != DC_TOL_DISCRETE && k != DC_TOL_TRIVIAL)) return 0;
    size_t *cnt = calloc(na + ni + 1, sizeof *cnt), *one = calloc(na + ni + 1, sizeof *one);
    int ok = cnt && one, ovf = 0; DcRat d0, d1, o;
    ok = ok && !ct_dist(m, c->tin, ct_el(m, c->audit, 0), ct_el(m, c->audit, 0), &d0, &ovf) && !ct_dist(m, c->tin, ct_el(m, c->audit, 0), ct_el(m, c->audit, 1), &d1, &ovf);
    DcRat b0 = eta, b1 = eta;
    if (ok) { b0 = dc_rat_add(dc_rat_mul(L, d0, &ovf), eta, &ovf); b1 = dc_rat_add(dc_rat_mul(L, d1, &ovf), eta, &ovf); }
    for (size_t i = 0; ok && !ovf && i < n; i++) {
        int u = fa->table[c->asub ? m->car[c->audit].sub_idx[i] : (int)i], v = fi->table[c->isub ? m->car[c->audit].sub_idx[i] : (int)i];
        if (u < 0 || v < 0 || (size_t)u >= na || (size_t)v >= ni) { ok = 0; break; }
        cnt[u]++; one[u] = i; cnt[na + (size_t)v]++; one[na + (size_t)v] = i;
        ok = !ct_dist(m, c->tout, ct_el(m, fa->to, u), ct_el(m, fi->to, v), &o, &ovf) && !ovf && dc_rat_cmp(o, b0) <= 0;
    }
    for (size_t u = 0; ok && !ovf && u < na; u++) for (size_t v = 0; ok && !ovf && cnt[u] && v < ni; v++) {
        if (!cnt[na + v] || (cnt[u] == 1 && cnt[na + v] == 1 && one[u] == one[na + v])) continue;   /* not realised by any x != y */
        ok = !ct_dist(m, c->tout, ct_el(m, fa->to, (int)u), ct_el(m, fi->to, (int)v), &o, &ovf) && !ovf && dc_rat_cmp(o, b1) <= 0;
    }
    free(cnt); free(one); return ok && !ovf;
}
static Sx *ct_check(DcRun *r, const Sx *q) {
    DcModule *m = r->m; char why[240]; CtImpl c; DcRat L, eta; int ovf = 0;
    if (q->n != 3 || q->items[1]->kind != SX_SYM || ct_grade(q->items[2], &L, &eta))
        return dc_invalid(m, "CheckImplementation: expected (CheckImplementation Implementation (Grade L eta)) with L, eta >= 0");
    int rc = ct_load(m, q->items[1]->text, &c, why, sizeof why);
    if (rc == -2) return dc_unsupported(m, "CheckImplementation: %s", why);
    if (rc) return dc_invalid(m, "CheckImplementation: %s", why);
    size_t n = m->car[c.audit].n;
    Sx *subj = dc_form("Subject", dc_form("Implementation", dc_sym(c.name), NULL), NULL);
    if (c.rid_unmeasured)   /* never assume fresh evidence: no verdict either way */
        return dc_envelope(m, VERDICT_HOLDS, 0, dc_claim_of(q, "Literal"), subj, NULL,
                           dc_form("Evidence", dc_form("Open", dc_form("Fork", dc_sym(c.fork), dc_form("Of", dc_sym(c.fork_mach), NULL), dc_form("Merge", dc_sym(c.fork_label), NULL), dc_form("Shared", dc_sym("Unmeasured"), NULL), NULL), NULL), NULL),
                           "the fork's shared-distinction correspondence is unmeasured (receipt identities not recorded), so the merge cannot be reconciled and a merge-dependent claim is Unknown");
    size_t audited = 0; int by_image = ct_all_by_image(m, &c, L, eta);
    if (by_image) audited = n * n;
    /* EX1-FORK (ours), speed only: the output distance depends only on the two image indices, so it is computed once per
     * index pair.  Audit order, and so the witness, is unchanged. */
    const DcMap *fa = &m->map[c.actual], *fi = &m->map[c.ideal];
    size_t na = m->car[fa->to].n, ni = m->car[fi->to].n;
    DcRat *memo = n > 64 && na && ni && na <= 1024 && ni <= 1024 ? calloc(na * ni, sizeof *memo) : NULL;   /* d == 0: not computed yet */
    for (size_t i = 0; !by_image && i < n; i++) for (size_t j = 0; j < n; j++) {
        DcRat din, dout;
        const Sx *xa = ct_el(m, c.audit, (int)i), *xb = ct_el(m, c.audit, (int)j);
        if (c.pairs) {   /* MG-PAIRS: only pairs P accepts are audited */
            Sx *arg = sx_list(), *pv = NULL; char pw[200]; sx_push(arg, sx_sym("Tuple")); sx_push(arg, sx_copy(xa)); sx_push(arg, sx_copy(xb));
            int prc = dc_eval_map_at_logic(m, c.pairs, arg, &pv, pw, sizeof pw); sx_free(arg);
            int acc = prc == 1 ? (sx_is_sym(pv, "True") ? 1 : sx_is_sym(pv, "False") ? 0 : -1) : -1; sx_free(pv);
            if (acc < 0) { free(memo); sx_free(subj); return dc_unsupported(m, "CheckImplementation %s: Pairs Map %s has no Bool value in this engine at an audit pair (%s)", c.name, c.pairs, prc == 1 ? "not a Bool" : pw[0] ? pw : "no value"); }
            if (!acc) continue;
        }
        audited++;
        int ia = fa->table[c.asub ? m->car[c.audit].sub_idx[i] : (int)i], ib = fi->table[c.isub ? m->car[c.audit].sub_idx[j] : (int)j];
        DcRat *mm = memo && ia >= 0 && ib >= 0 && (size_t)ia < na && (size_t)ib < ni ? &memo[(size_t)ia * ni + (size_t)ib] : NULL;
        int bad = ct_dist(m, c.tin, xa, xb, &din, &ovf);
        if (!bad && mm && mm->d) dout = *mm;
        else if (!bad) { bad = ct_dist(m, c.tout, ct_el(m, fa->to, ia), ct_el(m, fi->to, ib), &dout, &ovf); if (!bad && !ovf && mm) *mm = dout; }
        if (bad) { free(memo); sx_free(subj); return dc_unsupported(m, "CheckImplementation %s: a value has no distance under the declared tolerance", c.name); }
        DcRat bound = dc_rat_add(dc_rat_mul(L, din, &ovf), eta, &ovf);
        if (ovf) { free(memo); sx_free(subj); return dc_unsupported(m, "CheckImplementation %s: rational overflow", c.name); }
        if (dc_rat_cmp(dout, bound) > 0) {
            free(memo);
            Sx *w = dc_form("Witness", dc_form("Pair", dc_form("Audited", ct_show(xa), NULL), dc_form("Reference", ct_show(xb), NULL), NULL),
                            dc_form("OutputGap", rsx(dout), NULL), dc_form("Bound", rsx(bound), NULL), NULL);
            return dc_envelope(m, VERDICT_FAILS, 1, dc_claim_of(q, "Literal"), subj, NULL, dc_form("Evidence", w, NULL), "an audited pair violates the affine bound");
        }
    }
    free(memo);
    return dc_envelope(m, VERDICT_HOLDS, 1, dc_claim_of(q, "Literal"), subj, dc_form("Value", dc_form("Grade", rsx(L), rsx(eta), NULL), NULL),
                       dc_form("Evidence", dc_form("AuditedPairs", dc_int((int)audited), NULL), NULL), NULL);
}
/* Resolve (Output D Value) to a Checked/Conditional Derive slot (mirrors ops_abs.c output_slot). */
static int ct_slot(DcRun *r, const Sx *x, char *why, size_t wn) {
    if (!sx_head_is(x, "Output") || x->n != 3 || x->items[1]->kind != SX_SYM || !sx_is_sym(x->items[2], "Value")) { snprintf(why, wn, "expected (Output Derive Value)"); return -1; }
    int d = dc_find_derive(r->m, x->items[1]->text);
    if (d < 0) { snprintf(why, wn, "names no declared Derive (%s)", x->items[1]->text); return -1; }
    const Sx *res = dc_run_derive(r, d);
    if (!res) { snprintf(why, wn, "Derive %s: cyclic reference", x->items[1]->text); return -1; }
    DcStatus st = dc_result_status(res);
    if (st == DC_UNSUPPORTED) { snprintf(why, wn, "premise Derive %s is Unsupported", x->items[1]->text); return -2; }
    if (st == DC_UNKNOWN) { snprintf(why, wn, "premise Derive %s is Unknown", x->items[1]->text); return -4; }   /* review-2 F1 neg5: Unknown propagates */
    if (st != DC_CHECKED && st != DC_CONDITIONAL) { snprintf(why, wn, "Derive %s is neither Checked nor Conditional (%s)", x->items[1]->text, dc_status_name(st)); return -3; }
    return d;
}
static Sx *ct_then(DcRun *r, const Sx *q) {
    DcModule *m = r->m; char why[240]; CtImpl c[2]; DcRat L[2], e[2]; int ovf = 0;
    if (q->n != 3) return dc_invalid(m, "ThenContracts: expected (ThenContracts (Output First Value) (Output Second Value))");
    for (int k = 0; k < 2; k++) {
        int d = ct_slot(r, q->items[1 + k], why, sizeof why);
        if (d == -2) return dc_unsupported(m, "ThenContracts: %s", why);
        if (d == -4) return dc_envelope(m, VERDICT_HOLDS, 0, dc_claim_of(q, "Literal"), dc_form("Subject", NULL), NULL,
                                        dc_form("Evidence", dc_form("Open", dc_form("Premise", sx_copy(q->items[1 + k]), NULL), NULL), NULL),
                                        "a premise is Unknown (e.g. receipt identities unmeasured), so the composite is Unknown");
        if (d == -3) return dc_invalid(m, "ThenContracts: %s", why);
        if (d < 0) return dc_invalid(m, "ThenContracts: %s", why);
        const Sx *res = dc_run_derive(r, d), *cl = kid(res, "Claim"), *rq = cl && cl->n >= 2 ? cl->items[1] : NULL;
        if (!rq || !sx_head_is(rq, "CheckImplementation") || rq->n != 3 || rq->items[1]->kind != SX_SYM) return dc_invalid(m, "ThenContracts: premise %d is not a CheckImplementation", k + 1);
        int rc = ct_load(m, rq->items[1]->text, &c[k], why, sizeof why);
        if (rc == -2) return dc_unsupported(m, "ThenContracts: %s", why);
        if (rc) return dc_invalid(m, "ThenContracts: %s", why);
        if (ct_grade(kid(kid(res, "Value"), "Grade"), &L[k], &e[k])) return dc_invalid(m, "ThenContracts: premise %d carries no (Value (Grade L eta))", k + 1);
    }
    if (c[0].tout != c[1].tin) return dc_invalid(m, "ThenContracts: %s's OutputDistance is not %s's InputDistance", c[0].name, c[1].name);
    for (size_t i = 0; i < m->car[c[0].audit].n; i++) for (int w = 0; w < 2; w++) {
        DcRat v, y; int found = 0;
        if (ct_out(m, w ? c[0].actual : c[0].ideal, (w ? c[0].asub : c[0].isub) ? m->car[c[0].audit].sub_idx[i] : (int)i, &v))   /* T-BVTABLE: Subset audit */ return dc_unsupported(m, "ThenContracts: a value of %s is not rational", c[0].name);
        for (size_t j = 0; j < m->car[c[1].audit].n && !found; j++) found = !ct_val(m, c[1].audit, (int)j, &y) && !dc_rat_cmp(v, y);
        if (!found) return dc_invalid(m, "ThenContracts: a value %s's %s produces lies outside %s's Audit carrier", c[0].name, w ? "Actual" : "Ideal", c[1].name);
    }
    DcRat Lc = dc_rat_mul(L[1], L[0], &ovf), ec = dc_rat_add(dc_rat_mul(L[1], e[0], &ovf), e[1], &ovf);
    if (ovf) return dc_unsupported(m, "ThenContracts: rational overflow");
    Sx *ev = dc_form("Evidence", dc_form("Composition", dc_form("Rule", dc_sym("AffineComposition"), NULL),
                     dc_form("First", dc_sym(c[0].name), dc_form("Grade", rsx(L[0]), rsx(e[0]), NULL), NULL),
                     dc_form("Second", dc_sym(c[1].name), dc_form("Grade", rsx(L[1]), rsx(e[1]), NULL), NULL), NULL), NULL);
    Sx *subj = dc_form("Subject", dc_form("Composite", dc_sym(c[0].name), dc_sym(c[1].name), NULL), NULL);
    return dc_envelope(m, VERDICT_HOLDS, 1, dc_claim_of(q, "Literal"), subj, dc_form("Value", dc_form("Grade", rsx(Lc), rsx(ec), NULL), NULL), ev, NULL);
}
Sx *dc_req_contracts(DcRun *r, const Sx *q, const char *h) {
    if (!strcmp(h, "CheckImplementation")) return ct_check(r, q);
    if (!strcmp(h, "ThenContracts")) return ct_then(r, q);
    return NULL;
}
