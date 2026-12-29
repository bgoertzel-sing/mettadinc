/* T-EX1-FEWEST, beyond release only (docs/WEAKEST_CODES.md): WeakestWithin with (Objective Codes) and
 * Kind Behavioral.  Without a Family the fewest codes is the chromatic number of the conflict graph
 * (x, y in conflict when d_beh^g(x,y) > bound, doc03 l.864-877): the lower bound is a clique of k states, or a
 * refutation of k-1 codes replayed by cake_lpr.  With (Family F) every member of the declared family is
 * evaluated (doc03 l.925-928).  With no checker configured
 * the pinned solver's refutation gives Conditional (doc03 l.1106-1107).  Anything else not certified is Unsupported. */
#include "graded.h"
#include "ops_run.h"
#include "api.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static Sx *rs(DcRat r) { char b[48]; dc_rat_str(r, b, sizeof b); return dc_sym(b); }

/* ---- largest clique, branch and bound on 256-bit sets with greedy coloring bounds ---- */
typedef struct { uint64_t w[4]; } Bs;
#define BS_HAS(s, i) (((s).w[(i) >> 6] >> ((i) & 63)) & 1)
#define BS_SET(s, i) ((s).w[(i) >> 6] |= (uint64_t)1 << ((i) & 63))
#define BS_CLR(s, i) ((s).w[(i) >> 6] &= ~((uint64_t)1 << ((i) & 63)))
static int bs_first(const Bs *s) { for (int k = 0; k < 4; k++) if (s->w[k]) return k * 64 + __builtin_ctzll(s->w[k]); return -1; }
typedef struct { Bs adj[256]; int best[256], nb, cur[256]; long nodes, cap; } Clq;
static void clq_rec(Clq *q, Bs P, int sz) {
    int ord[256], col[256], m = 0, c = 0;
    if (q->nodes++ >= q->cap) return;
    for (Bs U = P; bs_first(&U) >= 0;) {
        Bs Q = U; int v; c++;
        while ((v = bs_first(&Q)) >= 0) {
            BS_CLR(U, v); BS_CLR(Q, v); for (int k = 0; k < 4; k++) Q.w[k] &= ~q->adj[v].w[k];
            ord[m] = v; col[m++] = c; }
    }
    for (int i = m; i-- > 0;) {
        if (sz + col[i] <= q->nb) return;
        int v = ord[i]; q->cur[sz] = v;
        if (sz + 1 > q->nb) { q->nb = sz + 1; memcpy(q->best, q->cur, (size_t)q->nb * sizeof(int)); }
        Bs N = P; for (int k = 0; k < 4; k++) N.w[k] &= q->adj[v].w[k];
        clq_rec(q, N, sz + 1); BS_CLR(P, v);
    }
}
/* A clique of the conflict graph (sorted).  When the node cap is hit it may not be a largest one, which costs
 * strength, not soundness: it is only used as a lower bound and to fix the first codes. */
static int max_clique(int n, const unsigned char *cf, int *out) {
    Clq *q = calloc(1, sizeof *q); Bs P = {{0, 0, 0, 0}}; int ord[256], deg[256]; q->cap = 20000000;
    /* states renumbered by conflict degree, largest first (ties to the first state): the initial order of MCQ */
    for (int x = 0; x < n; x++) { ord[x] = x; deg[x] = 0; for (int y = 0; y < n; y++) deg[x] += cf[x * n + y]; }
    for (int i = 1; i < n; i++) { int v = ord[i], j = i; while (j > 0 && deg[ord[j - 1]] < deg[v]) { ord[j] = ord[j - 1]; j--; } ord[j] = v; }
    for (int i = 0; i < n; i++) { BS_SET(P, i); for (int j = 0; j < n; j++) if (cf[ord[i] * n + ord[j]]) BS_SET(q->adj[i], j); }
    for (int i = 0; i < n; i++) {   /* a greedy clique in that order starts the bound */
        int ok = 1; for (int j = 0; j < q->nb && ok; j++) ok = BS_HAS(q->adj[i], q->best[j]);
        if (ok) q->best[q->nb++] = i; }
    clq_rec(q, P, 0);
    int m = q->nb; Bs s = {{0, 0, 0, 0}}; for (int i = 0; i < m; i++) BS_SET(s, ord[q->best[i]]);
    m = 0; for (int x = 0; x < n; x++) if (BS_HAS(s, x)) out[m++] = x;
    free(q); return m;
}
/* DSATUR coloring, ties to the larger degree, then to the first state. */
static int dsatur(int n, const unsigned char *cf, int *col) {
    int k = 0; for (int v = 0; v < n; v++) col[v] = -1;
    for (int it = 0; it < n; it++) {
        int bv = -1, bs = -1, bd = -1; unsigned char used[257];
        for (int v = 0; v < n; v++) { if (col[v] >= 0) continue;
            int s = 0, d = 0; memset(used, 0, sizeof used);
            for (int u = 0; u < n; u++) if (cf[v * n + u]) { d++; if (col[u] >= 0 && !used[col[u]]) { used[col[u]] = 1; s++; } }
            if (s > bs || (s == bs && d > bd)) { bv = v; bs = s; bd = d; } }
        memset(used, 0, sizeof used); for (int u = 0; u < n; u++) if (cf[bv * n + u] && col[u] >= 0) used[col[u]] = 1;
        int c = 0; while (used[c]) c++;
        col[bv] = c; if (c + 1 > k) k = c + 1;
    }
    return k;
}

/* ---- declared families ---- */
typedef struct { int kind; /* 1 IntervalProduct tied, 2 RoundedGrid */ int f1, f2, n1; int map1, map2, lo1, hi1, lo2, hi2; } Fam;
static int sx_int(const Sx *s, int *o) { DcRat r; if (dc_sx_rat(s, &r) || r.d != 1 || r.n < 0 || r.n > 1000000) return -1; *o = (int)r.n; return 0; }

/* 0 ok; else *err is the answer. */
static int fam_read(DcModule *m, int mi, const char *fn, Fam *F, Sx **err) {
    const Sx *d = NULL; int seen = 0; memset(F, 0, sizeof *F);
    for (size_t i = 1; i < m->source->n; i++) { const Sx *it = m->source->items[i];
        if (sx_head_is(it, "EncodingFamily") && it->n >= 2 && sx_is_sym(it->items[1], fn)) { d = it; seen++; } }
    if (!d) { *err = dc_invalid(m, "WeakestWithin: field Family names no declared EncodingFamily (%s)", fn); return -1; }
    if (seen > 1) { *err = dc_invalid(m, "WeakestWithin: EncodingFamily %s is declared twice", fn); return -1; }
    const Sx *of = NULL, *gen = NULL;
    for (size_t i = 2; i < d->n; i++) { const Sx *f = d->items[i];
        if (sx_head_is(f, "Of") && f->n == 2 && f->items[1]->kind == SX_SYM && !of) of = f->items[1];
        else if (sx_head_is(f, "Generator") && f->n == 2 && !gen) gen = f->items[1];
        else { *err = dc_invalid(m, "EncodingFamily %s: field %zu is not (Of Machine) or (Generator g)", fn, i - 1); return -1; } }
    if (!of || !gen) { *err = dc_invalid(m, "EncodingFamily %s: (Of Machine) and (Generator g) are required", fn); return -1; }
    if (strcmp(of->text, m->mach[mi].name)) { *err = dc_invalid(m, "WeakestWithin: EncodingFamily %s is of machine %s, not %s", fn, of->text, m->mach[mi].name); return -1; }
    const DcCarrier *S = &m->car[m->mach[mi].states];
    if (sx_head_is(gen, "IntervalProduct")) {
        const Sx *t = gen->n == 4 ? gen->items[3] : NULL;
        if (!t || !sx_head_is(t, "Tied") || t->n != 2 || !sx_is_sym(t->items[1], "True") || gen->items[1]->kind != SX_SYM || gen->items[2]->kind != SX_SYM || strcmp(gen->items[1]->text, gen->items[2]->text)) {
            *err = dc_unsupported(m, "EncodingFamily %s: IntervalProduct is supported only as (IntervalProduct C C (Tied True))", fn); return -1; }
        int c = dc_find_carrier(m, gen->items[1]->text);
        if (c < 0) { *err = dc_invalid(m, "EncodingFamily %s: IntervalProduct names no declared carrier (%s)", fn, gen->items[1]->text); return -1; }
        size_t k = m->car[c].n;
        if (k < 1 || k > 16) { *err = dc_unsupported(m, "EncodingFamily %s: IntervalProduct over a carrier of %zu elements is outside the engine (1 to 16)", fn, k); return -1; }
        for (size_t i = 0; i < k; i++) { DcRat a, b; if (dc_sx_rat(m->car[c].elems[i], &a) || (i && (dc_sx_rat(m->car[c].elems[i - 1], &b) || dc_rat_cmp(b, a) >= 0))) {
            *err = dc_unsupported(m, "EncodingFamily %s: IntervalProduct needs a carrier of numbers in increasing order", fn); return -1; } }
        for (size_t x = 0; x < S->n; x++) { const Sx *e = S->elems[x];
            if (!sx_head_is(e, "Tuple") || e->n != 3 || dc_carrier_index(&m->car[c], e->items[1]) < 0 || dc_carrier_index(&m->car[c], e->items[2]) < 0) {
                *err = dc_invalid(m, "EncodingFamily %s: the states of %s are not pairs over %s", fn, of->text, gen->items[1]->text); return -1; } }
        F->kind = 1; F->f1 = c; F->n1 = (int)k; return 0;
    }
    if (sx_head_is(gen, "RoundedGrid")) {
        int *mp[2] = { &F->map1, &F->map2 }, *lo[2] = { &F->lo1, &F->lo2 }, *hi[2] = { &F->hi1, &F->hi2 };
        if (gen->n != 3) { *err = dc_unsupported(m, "EncodingFamily %s: RoundedGrid is supported only with two (map lo hi) components", fn); return -1; }
        for (int j = 0; j < 2; j++) { const Sx *c = gen->items[j + 1];
            if (c->kind != SX_LIST || c->n != 3 || c->items[0]->kind != SX_SYM || sx_int(c->items[1], lo[j]) || sx_int(c->items[2], hi[j]) || *lo[j] < 1 || *hi[j] < *lo[j]) {
                *err = dc_invalid(m, "EncodingFamily %s: RoundedGrid component %d is not (map lo hi) with 1 <= lo <= hi", fn, j + 1); return -1; }
            int k = dc_find_map(m, c->items[0]->text);
            if (k < 0) { *err = dc_invalid(m, "EncodingFamily %s: RoundedGrid names no declared map (%s)", fn, c->items[0]->text); return -1; }
            if (m->map[k].from != m->mach[mi].states) { *err = dc_invalid(m, "EncodingFamily %s: map %s is not on the states of %s", fn, c->items[0]->text, of->text); return -1; }
            for (size_t x = 0; x < S->n; x++) { DcRat r; if (dc_sx_rat(m->car[m->map[k].to].elems[m->map[k].table[x]], &r) || r.n < 0) {
                *err = dc_unsupported(m, "EncodingFamily %s: map %s has a value that is not a nonnegative rational", fn, c->items[0]->text); return -1; } }
            *mp[j] = k; }
        if ((long)(F->hi1 - F->lo1 + 1) * (F->hi2 - F->lo2 + 1) > 65536) { *err = dc_unsupported(m, "EncodingFamily %s: more than 65536 grids is outside the engine", fn); return -1; }
        F->kind = 2; return 0;
    }
    *err = dc_unsupported(m, "EncodingFamily %s: generator %s is outside the engine (IntervalProduct, RoundedGrid)", fn, gen->kind == SX_LIST && gen->n && gen->items[0]->kind == SX_SYM ? gen->items[0]->text : "?"); return -1;
}
/* Labels of member number idx (declaration order of the parameters, last fastest for grids; for buckets the bits
 * of idx are the cuts after element 0, 1, ...).  Returns the number of codes, -1 on overflow. */
static int fam_member(const DcModule *m, const Fam *F, int states, size_t n, long idx, int *lab) {
    const DcCarrier *S = &m->car[states]; int a[256], b[256], k = 0;
    if (F->kind == 1) {
        int bk[16]; bk[0] = 0; for (int i = 1; i < F->n1; i++) bk[i] = bk[i - 1] + (int)((idx >> (i - 1)) & 1);
        for (size_t x = 0; x < n; x++) { a[x] = bk[dc_carrier_index(&m->car[F->f1], S->elems[x]->items[1])]; b[x] = bk[dc_carrier_index(&m->car[F->f1], S->elems[x]->items[2])]; }
    } else {
        int w = F->hi2 - F->lo2 + 1, g1 = F->lo1 + (int)(idx / w), g2 = F->lo2 + (int)(idx % w);
        for (size_t x = 0; x < n; x++) for (int j = 0; j < 2; j++) {   /* round half up: floor(v g + 1/2) = floor((2 p g + q) / 2q) */
            const DcMap *mp = &m->map[j ? F->map2 : F->map1]; DcRat r; int g = j ? g2 : g1;
            if (dc_sx_rat(m->car[mp->to].elems[mp->table[x]], &r)) return -1;
            __int128 v = ((__int128)2 * r.n * g + r.d) / ((__int128)2 * r.d); if (v > 1000000000) return -1;
            (j ? b : a)[x] = (int)v; }
    }
    for (size_t x = 0; x < n; x++) { lab[x] = -1; for (size_t y = 0; y < x; y++) if (a[y] == a[x] && b[y] == b[x]) { lab[x] = lab[y]; break; } if (lab[x] < 0) lab[x] = k++; }
    return k;
}

Sx *dc_weakest_codes(DcRun *run, const Sx *q, int slot, int mi, DcRat bound, DcRat g, const char *gtxt, int law, const char *fam) {
    DcModule *m = run->m; const char *mn = m->mach[mi].name; char why[200] = "";
    Fam F; Sx *err = NULL; if (fam && fam_read(m, mi, fam, &F, &err)) return err;
    DcView v; dc_view_of_machine(m, mi, &v); size_t n = v.n;
    if (n > 256) { dc_view_free(&v); return dc_unsupported(m, "WeakestWithin: more than 256 states is outside the M2 table engine"); }
    if (!n) { dc_view_free(&v); return dc_invalid(m, "WeakestWithin: machine %s has no states", mn); }
    size_t N = n * n; int ovf = 0, agree = 1;
    DcRat *d0 = calloc(N, sizeof *d0), *bf = calloc(N, sizeof *bf), *rf = calloc(N, sizeof *rf);
    unsigned char *cf = calloc(N, 1); int lab[256], cls[256], clq[256], nc = 0, k = 0; Sx *res = NULL;
    if (dc_g_seed(m, &v, d0) || dc_g_beh_bfs(&v, d0, g, -1, bf) || dc_g_beh_ref(&v, d0, g, -1, rf)) {
        res = dc_unsupported(m, "WeakestWithin: a rational left the 64-bit exact range"); goto done; }
    for (size_t i = 0; i < N; i++) { if (dc_rat_cmp(bf[i], rf[i])) agree = 0; cf[i] = dc_rat_cmp(bf[i], bound) > 0; }
    char dg[65] = ""; int nv = 0; size_t ncl = 0; long count = 0, adm = 0, bidx = -1; int refuted = 0, cond = 0;
    if (fam) {
        long tot = F.kind == 1 ? 1L << (F.n1 - 1) : (long)(F.hi1 - F.lo1 + 1) * (F.hi2 - F.lo2 + 1); int t[256];
        for (long i = 0; i < tot; i++) {
            int c = fam_member(m, &F, v.states, n, i, t), ok = 1;
            if (c < 0) { res = dc_unsupported(m, "WeakestWithin: a rounded value of family %s left the exact range", fam); goto done; }
            count++;
            for (size_t x = 0; x < n && ok; x++) for (size_t y = x + 1; y < n; y++) if (t[x] == t[y] && cf[x * n + y]) { ok = 0; break; }
            if (!ok) continue;
            adm++; if (bidx < 0 || c < k) { bidx = i; k = c; memcpy(lab, t, n * sizeof *t); }
        }
        if (bidx < 0) { res = dc_unsupported(m, "WeakestWithin: no member of family %s is within the bound (%ld members searched); the answer form for an empty frontier is not defined", fam, count); goto done; }
    } else {
        nc = max_clique((int)n, cf, clq);
        for (int i = 0; i < nc; i++) for (int j = i + 1; j < nc; j++) if (!cf[(size_t)clq[i] * n + clq[j]]) { res = dc_unsupported(m, "WeakestWithin: internal clique check failed"); goto done; }
        k = dsatur((int)n, cf, lab);
        if (k > nc && !dc_sym_backend_ready(why, sizeof why) && !(cond = dc_sym_solver_only())) {
            res = dc_unsupported(m, "WeakestWithin: (Objective Codes) found %d codes and a clique of %d; closing the gap needs a checked refutation, and %s", k, nc, why); goto done; }
        while (k > nc) {
            int t[256], r = dc_sym_color_model((int)n, cf, clq, nc, k - 1, t, dg, &nv, &ncl, why, sizeof why);
            if (r < 0) { res = dc_unsupported(m, "WeakestWithin: (Objective Codes) lower bound not certified: %s", why); goto done; }
            if (r == 0) {
                if (cond) { refuted = 1; break; }   /* the solver's word only: Conditional below */
                r = dc_sym_color_refute((int)n, cf, clq, nc, k - 1, dg, &nv, &ncl, why, sizeof why);
                if (r != 1) { res = dc_unsupported(m, "WeakestWithin: (Objective Codes) lower bound not certified: %s", why); goto done; }
                refuted = 1; break; }
            int used[256] = {0}, c = 0; for (size_t x = 0; x < n; x++) if (!used[t[x]]) { used[t[x]] = 1; c++; }
            memcpy(lab, t, n * sizeof *t); k = c;
        }
    }
    /* recompute codes, defect and weakness from the labels (the certified upper bound) */
    DcRat defect = {0, 1}; long sq = 0; int kk = 0;
    for (size_t x = 0; x < n; x++) { cls[x] = (int)x; for (size_t y = 0; y < x; y++) if (lab[y] == lab[x]) { cls[x] = (int)y; break; } if (cls[x] == (int)x) kk++; }
    for (size_t x = 0; x < n; x++) for (size_t y = 0; y < n; y++) if (cls[x] == cls[y]) { sq++; defect = dc_rat_max(defect, bf[x * n + y]); }
    if (kk != k || dc_rat_cmp(defect, bound) > 0) { res = dc_unsupported(m, "WeakestWithin: internal check of the returned partition failed"); goto done; }
    const DcCarrier *S = &m->car[v.states];
    Sx *val = dc_form("WeakestPartition", dc_form("Representation", dc_sym(slot >= 0 ? m->der[slot].name : "?"), NULL),
        dc_blocks_sx(S, n, cls, "Partition"), dc_form("Codes", dc_int(k), NULL), NULL);
    Sx *par = NULL;
    if (fam && F.kind == 1) { const DcCarrier *C = &m->car[F.f1]; par = dc_form("Buckets", NULL); int s = 0;
        for (int i = 0; i < F.n1; i++) if (i == F.n1 - 1 || ((bidx >> i) & 1)) { sx_push(par, dc_form("Interval", sx_copy(C->elems[s]), sx_copy(C->elems[i]), NULL)); s = i + 1; } }
    if (fam && F.kind == 2) { int w = F.hi2 - F.lo2 + 1;
        par = dc_form("Grid", dc_form(m->map[F.map1].name, dc_int(F.lo1 + bidx / w), NULL), dc_form(m->map[F.map2].name, dc_int(F.lo2 + bidx % w), NULL), NULL); }
    if (par) sx_push(val, dc_form("Member", par, NULL));
    sx_push(val, dc_form("Weakness", rs(dc_rat(sq, (int64_t)N, &ovf)), NULL));
    sx_push(val, dc_form("Defect", dc_form("Interval", rs(defect), rs(defect), NULL), NULL));
    sx_push(val, dc_form("Bound", rs(bound), NULL)); sx_push(val, dc_form("Kind", dc_sym("Behavioral"), NULL));
    sx_push(val, dc_form("Under", dc_sym(m->meas[law].name), NULL)); sx_push(val, dc_form("Objective", dc_sym("Codes"), NULL));
    if (fam) sx_push(val, dc_form("Family", dc_sym(fam), NULL));
    sx_push(val, dc_form("Optimality", dc_sym(cond && refuted ? "Conditional" : "Checked"), NULL));
    Sx *c1;
    if (fam) c1 = dc_form("Certificate", dc_form("Kind", dc_sym("ExhaustiveSearch"), NULL), dc_form("Family", dc_sym(fam), NULL),
                          dc_form("Count", dc_int(count), NULL), dc_form("Admissible", dc_int(adm), NULL), NULL);
    else {
        Sx *cs = dc_form("Clique", NULL); for (int i = 0; i < nc; i++) sx_push(cs, sx_copy(S->elems[clq[i]]));
        if (refuted && cond) c1 = dc_form("Certificate", dc_form("Kind", dc_sym("SolverRefutation"), NULL), dc_form("Codes", dc_int(k), NULL),
                          dc_form("Refutes", dc_form("Codes", dc_int(k - 1), NULL), NULL), cs, dc_form("Variables", dc_int(nv), NULL),
                          dc_form("Clauses", dc_int((long)ncl), NULL), dc_form("Replayed", dc_sym("False"), NULL), NULL);
        else if (refuted) c1 = dc_form("Certificate", dc_form("Kind", dc_sym("ColoringRefutation"), NULL), dc_form("Codes", dc_int(k), NULL),
                          dc_form("Refutes", dc_form("Codes", dc_int(k - 1), NULL), NULL), cs, dc_form("Variables", dc_int(nv), NULL),
                          dc_form("Clauses", dc_int((long)ncl), NULL), dc_sym_cover_proof_form(dg), NULL);
        else c1 = dc_form("Certificate", dc_form("Kind", dc_sym("ConflictClique"), NULL), dc_form("Codes", dc_int(k), NULL), cs, NULL);
    }
    Sx *ker = dc_form("Kernel", NULL);
    for (size_t x = 0; x < n; x++) for (size_t y = x + 1; y < n; y++)
        if (!dc_rat_is_zero(bf[x * n + y])) sx_push(ker, dc_form("Entry", sx_copy(S->elems[x]), sx_copy(S->elems[y]), rs(bf[x * n + y]), NULL));
    Sx *ev = dc_form("Evidence", c1, dc_form("Certificate", dc_form("Kind", dc_sym("Prefixpoint"), NULL), dc_form("Discount", rs(g), NULL),
                dc_form("Horizon", dc_sym("Unbounded"), NULL), ker, NULL), NULL);
    if (ovf) { sx_free(val); sx_free(ev); res = dc_unsupported(m, "WeakestWithin: a rational left the 64-bit exact range"); goto done; }
    DcScope sc = {"M2-GradedDeterministic", -1, ""}; snprintf(sc.discount, sizeof sc.discount, "%s", gtxt);
    res = dc_envelope_scoped(m, VERDICT_HOLDS, agree, dc_claim_of(q, "Literal"), dc_form("Subject", dc_form("Machine", dc_sym(mn), NULL), NULL),
                             dc_form("Value", val, NULL), ev, NULL, &sc);
    dc_result_bind_models(res, mn, mn);
    if (refuted && cond && dc_sym_solver_conditional(res, dg)) { sx_free(res); res = dc_unsupported(m, "WeakestWithin: (Objective Codes) lower bound not certified: the assumption could not be recorded"); }
done:
    free(d0); free(bf); free(rf); free(cf); dc_view_free(&v);
    return res;
}
