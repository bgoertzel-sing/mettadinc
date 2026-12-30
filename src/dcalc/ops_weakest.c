/* M2: WeakestWithin (spec Section 4.7).  Over every partition of a machine's
 * states (an exhaustive search, enumerated as restricted growth strings), the
 * defect of a partition is its behavioral diameter max{d_beh^g(x,y) : x ~ y}
 * and its weakness under the uniform law is sum_B (|B|/n)^2.  The answer is the
 * first partition in enumeration order of largest weakness whose defect is
 * within the bound; its optimality is Checked because the search is exhaustive. */
#include "graded.h"
#include "ops_run.h"
#include "api.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define DC_WEAKEST_MAX_STATES 10
static Sx *rs(DcRat r) { char b[48]; dc_rat_str(r, b, sizeof b); return dc_sym(b); }

static int next_rgs(int *a, size_t n) {
    for (size_t i = n; i-- > 1;) {
        int mx = 0; for (size_t j = 0; j < i; j++) if (a[j] > mx) mx = a[j];
        if (a[i] <= mx) { a[i]++; for (size_t j = i + 1; j < n; j++) a[j] = 0; return 1; }
    }
    return 0;
}

/* T-EX1-WEAKEST, beyond release only (docs/WEAKEST_GREEDY_RADIUS.md).
 * radius == 0: (Search Greedy), complete-linkage agglomeration as in the ex1 oracle greedy():
 *   merge the admissible pair of largest gain |A||B|, ties to the least (min A, min B); stop when none.
 * radius == 1: (Kind Radius) (Objective Codes): fewest centers covering every state within the bound;
 *   the lower bound is a refutation of one center fewer, replayed by cake_lpr. */
static Sx *weakest_beyond(DcRun *run, const Sx *q, int slot, int mi, DcRat bound, DcRat g, const char *gtxt, int law, int radius) {
    DcModule *m = run->m; const char *mn = m->mach[mi].name; char why[200] = "";
    DcView v; dc_view_of_machine(m, mi, &v); size_t n = v.n;
    if (n > 256) { dc_view_free(&v); return dc_unsupported(m, "WeakestWithin: more than 256 states is outside the M2 table engine"); }
    if (!n) { dc_view_free(&v); return dc_invalid(m, "WeakestWithin: machine %s has no states", mn); }
    if (radius && !dc_sym_backend_ready(why, sizeof why)) { dc_view_free(&v);
        return dc_unsupported(m, "WeakestWithin: (Kind Radius) needs a checked lower bound, and %s", why); }
    size_t N = n * n; int ovf = 0, agree = 1;
    DcRat *d0 = calloc(N, sizeof *d0), *bf = calloc(N, sizeof *bf), *rf = calloc(N, sizeof *rf);
    if (dc_g_seed(m, &v, d0) || dc_g_beh_bfs(&v, d0, g, -1, bf) || dc_g_beh_ref(&v, d0, g, -1, rf)) ovf = 1;
    for (size_t i = 0; i < N; i++) if (dc_rat_cmp(bf[i], rf[i])) agree = 0;
    int *lab = malloc(n * sizeof *lab), *cls = malloc(n * sizeof *cls), *cen = malloc(n * sizeof *cen), k = 0;
    long merges = 0, sq = 0; DcRat defect = {0, 1}; char dg[65] = ""; int nv = 0; size_t ncl = 0;
    if (!radius) {
        int *size = malloc(n * sizeof *size), *alive = malloc(n * sizeof *alive);
        DcRat *diam = calloc(n, sizeof *diam), *CD = malloc(N * sizeof *CD);
        memcpy(CD, bf, N * sizeof *CD);
        for (size_t i = 0; i < n; i++) { lab[i] = (int)i; size[i] = 1; alive[i] = 1; }
        for (;;) {
            int bA = -1, bB = -1; long bg = -1; DcRat bm = {0, 1};
            for (size_t A = 0; A < n; A++) { if (!alive[A]) continue;
                for (size_t B = A + 1; B < n; B++) { if (!alive[B]) continue;
                    DcRat d = dc_rat_max(CD[A * n + B], dc_rat_max(diam[A], diam[B]));
                    long gain = (long)size[A] * size[B];
                    if (dc_rat_cmp(d, bound) <= 0 && gain > bg) { bg = gain; bA = (int)A; bB = (int)B; bm = d; } } }
            if (bA < 0) break;
            size[bA] += size[bB]; diam[bA] = bm; alive[bB] = 0; merges++;
            for (size_t x = 0; x < n; x++) if (lab[x] == bB) lab[x] = bA;
            for (size_t Z = 0; Z < n; Z++) if (alive[Z] && (int)Z != bA) {
                DcRat d = dc_rat_max(CD[bA * n + Z], CD[bB * n + Z]); CD[bA * n + Z] = d; CD[Z * n + bA] = d; }
        }
        for (size_t A = 0; A < n; A++) if (alive[A]) { k++; sq += (long)size[A] * size[A]; defect = dc_rat_max(defect, diam[A]); }
        free(size); free(alive); free(diam); free(CD);
    } else {
        unsigned char *wi = calloc(N, 1), *cov = calloc(n, 1);
        for (size_t i = 0; i < N; i++) wi[i] = dc_rat_cmp(bf[i], bound) <= 0;
        for (size_t left = n; left;) {   /* ours: greedy set cover upper set, most uncovered states first, ties to the first */
            int bc = -1; size_t bh = 0;
            for (size_t c = 0; c < n; c++) { size_t h = 0; for (size_t x = 0; x < n; x++) if (!cov[x] && wi[x * n + c]) h++; if (h > bh) { bh = h; bc = (int)c; } }
            if (bc < 0) break;
            cen[k++] = bc; for (size_t x = 0; x < n; x++) if (!cov[x] && wi[x * n + bc]) { cov[x] = 1; left--; }
        }
        int r = dc_sym_min_cover((int)n, wi, cen, &k, dg, &nv, &ncl, why, sizeof why);
        free(wi); free(cov);
        if (r != 1) { free(d0); free(bf); free(rf); free(lab); free(cls); free(cen); dc_view_free(&v);
            return dc_unsupported(m, "WeakestWithin: (Kind Radius) lower bound not certified: %s", why); }
        for (int i = 1; i < k; i++) for (int j = i; j > 0 && cen[j - 1] > cen[j]; j--) { int t = cen[j]; cen[j] = cen[j - 1]; cen[j - 1] = t; }
        for (size_t x = 0; x < n; x++) {   /* ours: nearest center, ties to the first in declaration order */
            int b = 0; for (int j = 1; j < k; j++) if (dc_rat_cmp(bf[x * n + cen[j]], bf[x * n + cen[b]]) < 0) b = j;
            lab[x] = cen[b]; defect = dc_rat_max(defect, bf[x * n + cen[b]]);
        }
        for (int j = 0; j < k; j++) { long s = 0; for (size_t x = 0; x < n; x++) if (lab[x] == cen[j]) s++; sq += s * s; }
        if (dc_rat_cmp(defect, bound) > 0) ovf = 1;   /* structural: never report a cover outside the bound */
    }
    for (size_t i = 0; i < n; i++) { cls[i] = (int)i; for (size_t j = 0; j < i; j++) if (lab[j] == lab[i]) { cls[i] = (int)j; break; } }
    const DcCarrier *S = &m->car[v.states];
    char bt[48]; dc_rat_str(bound, bt, sizeof bt);
    Sx *val = dc_form("WeakestPartition", dc_form("Representation", dc_sym(slot >= 0 ? m->der[slot].name : "?"), NULL),
        dc_blocks_sx(S, n, cls, "Partition"), NULL);
    if (radius) { Sx *rp = dc_form("Representatives", NULL); for (int j = 0; j < k; j++) sx_push(rp, sx_copy(S->elems[cen[j]]));
        sx_push(val, rp); sx_push(val, dc_form("Codes", dc_int(k), NULL)); }
    sx_push(val, dc_form("Weakness", rs(dc_rat(sq, (int64_t)N, &ovf)), NULL));
    sx_push(val, dc_form("Defect", dc_form("Interval", rs(defect), rs(defect), NULL), NULL));
    sx_push(val, dc_form("Bound", dc_sym(bt), NULL));
    sx_push(val, dc_form("Kind", dc_sym(radius ? "Radius" : "Behavioral"), NULL));
    sx_push(val, dc_form("Under", dc_sym(m->meas[law].name), NULL));
    sx_push(val, dc_form("Optimality", dc_sym(radius ? "Checked" : "Unknown"), NULL));
    Sx *ker = dc_form("Kernel", NULL);
    for (size_t x = 0; x < n; x++) for (size_t y = x + 1; y < n; y++)
        if (!dc_rat_is_zero(bf[x * n + y])) sx_push(ker, dc_form("Entry", sx_copy(S->elems[x]), sx_copy(S->elems[y]), rs(bf[x * n + y]), NULL));
    Sx *c1 = radius
        ? dc_form("Certificate", dc_form("Kind", dc_sym("CoverRefutation"), NULL), dc_form("Centers", dc_int(k), NULL),
                  dc_form("Refutes", dc_form("Centers", dc_int(k - 1), NULL), NULL), dc_form("Encoding", dc_sym("SequentialCounter"), NULL),
                  dc_form("Variables", dc_int(nv), NULL), dc_form("Clauses", dc_int((long)ncl), NULL), dc_sym_cover_proof_form(dg), NULL)
        : dc_form("Certificate", dc_form("Kind", dc_sym("GreedySearch"), NULL), dc_form("Linkage", dc_sym("Complete"), NULL),
                  dc_form("Merges", dc_int(merges), NULL), NULL);
    Sx *ev = dc_form("Evidence", c1,
        dc_form("Certificate", dc_form("Kind", dc_sym("Prefixpoint"), NULL), dc_form("Discount", rs(g), NULL),
                dc_form("Horizon", dc_sym("Unbounded"), NULL), ker, NULL), NULL);
    free(d0); free(bf); free(rf); free(lab); free(cls); free(cen); dc_view_free(&v);
    if (ovf) { sx_free(val); sx_free(ev); return dc_unsupported(m, "WeakestWithin: a rational left the 64-bit exact range"); }
    DcScope sc = {"M2-GradedDeterministic", -1, ""}; snprintf(sc.discount, sizeof sc.discount, "%s", gtxt);
    Sx *res = dc_envelope_scoped(m, VERDICT_HOLDS, agree, dc_claim_of(q, "Literal"), dc_form("Subject", dc_form("Machine", dc_sym(mn), NULL), NULL),
                                 dc_form("Value", val, NULL), ev, NULL, &sc);
    dc_result_bind_models(res, mn, mn);
    return res;
}

Sx *dc_req_weakest(DcRun *run, const Sx *q, int slot) {
    DcModule *m = run->m;
    if (q->n < 2 || q->items[1]->kind != SX_SYM) return dc_invalid(m, "WeakestWithin: field Machine missing or not a name");
    const char *mn = q->items[1]->text; int mi = dc_find_machine(m, mn);
    if (mi < 0) return dc_declared_unsupported(m, mn) ? dc_unsupported(m, "WeakestWithin: Machine %s is outside the M2 fragment", mn)
                                                      : dc_invalid(m, "WeakestWithin: field Machine names no declared machine (%s)", mn);
    DcRat bound = {0, 1}, g = {1, 1}; int hw = 0, hk = 0, hs = 0, law = -1; char gtxt[48] = "";
    int bey = dc_eval_beyond_release(), radius = 0, greedy = 0, hobj = 0, codes = 0; const char *fam = NULL;
    for (size_t i = 2; i < q->n; i++) {
        const Sx *f = q->items[i];
        if (sx_head_is(f, "Within") && f->n == 2 && !hw && !dc_sx_rat(f->items[1], &bound) && bound.n >= 0) { hw = 1; continue; }
        if (sx_head_is(f, "Kind") && f->n == 2 && f->items[1]->kind == SX_SYM && !hk) {
            if (bey && !strcmp(f->items[1]->text, "Radius")) { radius = 1; hk = 1; continue; }   /* T-EX1-WEAKEST */
            if (strcmp(f->items[1]->text, "Behavioral")) return dc_unsupported(m, "WeakestWithin: defect kind %s is outside the M2 fragment", f->items[1]->text);
            hk = 1; continue; }
        if (bey && sx_head_is(f, "Objective") && f->n == 2 && !hobj && (sx_is_sym(f->items[1], "Codes") || sx_is_sym(f->items[1], "Weakness"))) {   /* T-EX1-FEWEST */
            hobj = 1; codes = sx_is_sym(f->items[1], "Codes"); continue; }
        if (bey && sx_head_is(f, "Family") && f->n == 2 && f->items[1]->kind == SX_SYM && !fam) { fam = f->items[1]->text; continue; }   /* T-EX1-FEWEST */
        if (sx_head_is(f, "Discount") && f->n == 2 && !gtxt[0] && !dc_sx_rat(f->items[1], &g) && g.n > 0 && g.n <= g.d) { dc_rat_str(g, gtxt, sizeof gtxt); continue; }
        if (sx_head_is(f, "Under") && f->n == 2 && f->items[1]->kind == SX_SYM && law < 0) {
            law = dc_find_meas(m, f->items[1]->text);
            if (law < 0) return dc_declared_unsupported(m, f->items[1]->text) ? dc_unsupported(m, "WeakestWithin: law %s is outside the M2 fragment", f->items[1]->text)
                                                                             : dc_invalid(m, "WeakestWithin: field Under names no declared law (%s)", f->items[1]->text);
            continue; }
        if (sx_head_is(f, "Search") && f->n == 2 && f->items[1]->kind == SX_SYM && !hs) {
            if (bey && !strcmp(f->items[1]->text, "Greedy")) { greedy = 1; hs = 1; continue; }   /* T-EX1-WEAKEST */
            if (strcmp(f->items[1]->text, "Exhaustive")) return dc_unsupported(m, "WeakestWithin: search %s is outside the M2 fragment", f->items[1]->text);
            hs = 1; continue; }
        return dc_invalid(m, "WeakestWithin: field %zu is not (Within b), (Kind k), (Discount g), (Under law) or (Search s) with a valid value", i - 1);
    }
    if (bey) { hk = 1; hs = 1; }   /* ours (beyond, spec l.1920): Kind defaults to Behavioral, Search to Exhaustive */
    if (!hw || !hk || law < 0 || !hs) return dc_invalid(m, "WeakestWithin: (Within b), (Kind Behavioral), (Under law) and (Search Exhaustive) are required");
    if (radius && greedy) return dc_unsupported(m, "WeakestWithin: (Search Greedy) with (Kind Radius) is outside the beyond engine (Radius is searched exhaustively)");
    if (radius && !codes) return dc_unsupported(m, "WeakestWithin: (Kind Radius) is supported only with (Objective Codes), the fewest centers");
    if (m->meas[law].on != m->mach[mi].states) return dc_invalid(m, "WeakestWithin: law %s is not on the state carrier", m->meas[law].name);
    if (fam && (!codes || radius || greedy)) return dc_unsupported(m, "WeakestWithin: (Family %s) is supported only with (Kind Behavioral), (Objective Codes) and (Search Exhaustive)", fam);
    if (greedy && codes) return dc_unsupported(m, "WeakestWithin: (Search Greedy) with (Objective Codes) is outside the beyond engine (fewest codes is searched exhaustively)");
    if (codes && !radius) return dc_weakest_codes(run, q, slot, mi, bound, g, gtxt, law, fam);   /* T-EX1-FEWEST */
    if (greedy || radius) return weakest_beyond(run, q, slot, mi, bound, g, gtxt, law, radius);
    if (m->meas[law].on != m->mach[mi].states) return dc_invalid(m, "WeakestWithin: law %s is not on the state carrier", m->meas[law].name);
    DcView v; dc_view_of_machine(m, mi, &v); size_t n = v.n;
    if (n > DC_WEAKEST_MAX_STATES) { dc_view_free(&v); return dc_unsupported(m, "WeakestWithin: exhaustive search over more than %d states is outside the M2 table engine", DC_WEAKEST_MAX_STATES); }
    size_t N = n ? n * n : 1; int ovf = 0, agree = 1;
    DcRat *d0 = calloc(N, sizeof *d0), *bf = calloc(N, sizeof *bf), *rf = calloc(N, sizeof *rf);
    if (dc_g_seed(m, &v, d0) || dc_g_beh_bfs(&v, d0, g, -1, bf) || dc_g_beh_ref(&v, d0, g, -1, rf)) ovf = 1;
    for (size_t i = 0; i < n * n; i++) if (dc_rat_cmp(bf[i], rf[i])) agree = 0;
    int a[DC_WEAKEST_MAX_STATES] = {0}, best[DC_WEAKEST_MAX_STATES] = {0}; long bestsq = -1, count = 0; DcRat bestd = {0, 1};
    do {
        count++; DcRat diam = {0, 1}; long sq = 0;
        for (size_t i = 0; i < n; i++) for (size_t j = i + 1; j < n; j++) if (a[i] == a[j]) diam = dc_rat_max(diam, bf[i * n + j]);
        for (int b = 0; b < (int)n; b++) { long k = 0; for (size_t i = 0; i < n; i++) if (a[i] == b) k++; sq += k * k; }
        if (dc_rat_cmp(diam, bound) <= 0 && sq > bestsq) { bestsq = sq; bestd = diam; memcpy(best, a, sizeof a); }
    } while (n && next_rgs(a, n));
    int cls[DC_WEAKEST_MAX_STATES];
    for (size_t i = 0; i < n; i++) { cls[i] = (int)i; for (size_t j = 0; j < i; j++) if (best[j] == best[i]) { cls[i] = (int)j; break; } }
    const DcCarrier *S = &m->car[v.states];
    char bt[48]; dc_rat_str(bound, bt, sizeof bt);
    Sx *val = dc_form("WeakestPartition", dc_form("Representation", dc_sym(slot >= 0 ? m->der[slot].name : "?"), NULL),
        dc_blocks_sx(S, n, cls, "Partition"), dc_form("Weakness", rs(dc_rat(bestsq, (int64_t)(n * n), &ovf)), NULL),
        dc_form("Defect", dc_form("Interval", rs(bestd), rs(bestd), NULL), NULL), dc_form("Bound", dc_sym(bt), NULL),
        dc_form("Kind", dc_sym("Behavioral"), NULL), dc_form("Under", dc_sym(m->meas[law].name), NULL),
        dc_form("Optimality", dc_sym("Checked"), NULL), NULL);
    Sx *ker = dc_form("Kernel", NULL);
    for (size_t x = 0; x < n; x++) for (size_t y = x + 1; y < n; y++)
        if (!dc_rat_is_zero(bf[x * n + y])) sx_push(ker, dc_form("Entry", sx_copy(S->elems[x]), sx_copy(S->elems[y]), rs(bf[x * n + y]), NULL));
    Sx *ev = dc_form("Evidence",
        dc_form("Certificate", dc_form("Kind", dc_sym("ExhaustiveSearch"), NULL), dc_form("Family", dc_sym("AllPartitions"), NULL),
                dc_form("Count", dc_int(count), NULL), NULL),
        dc_form("Certificate", dc_form("Kind", dc_sym("Prefixpoint"), NULL), dc_form("Discount", rs(g), NULL),
                dc_form("Horizon", dc_sym("Unbounded"), NULL), ker, NULL), NULL);
    free(d0); free(bf); free(rf); dc_view_free(&v);
    if (ovf) { sx_free(val); sx_free(ev); return dc_unsupported(m, "WeakestWithin: a rational left the 64-bit exact range"); }
    DcScope sc = {"M2-GradedDeterministic", -1, ""}; snprintf(sc.discount, sizeof sc.discount, "%s", gtxt);
    Sx *res = dc_envelope_scoped(m, VERDICT_HOLDS, agree, dc_claim_of(q, "Literal"), dc_form("Subject", dc_form("Machine", dc_sym(mn), NULL), NULL),
                                 dc_form("Value", val, NULL), ev, NULL, &sc);
    dc_result_bind_models(res, mn, mn);
    return res;
}
