/* M2 graded deterministic engine (see graded.h). */
#include "graded.h"
#include "api.h"    /* EX1-WIDE: dc_eval_beyond_release */
#include "qrat.h"   /* EX1-WIDE: DcQ */
#include <stdlib.h>
#include <string.h>

static const DcRat ZERO = {0, 1}, ONE = {1, 1};

int dc_g_seed(const DcModule *m, const DcView *v, DcRat *d0) {
    size_t n = v->n; int ovf = 0;
    for (size_t i = 0; i < n * n; i++) d0[i] = ZERO;
    for (size_t k = 0; k < v->nobs; k++)
        for (size_t x = 0; x < n; x++) for (size_t y = 0; y < n; y++) {
            int a = v->obs[k][x], b = v->obs[k][y];
            DcRat d = v->obs_tol[k] >= 0 ? dc_tol_dist(m, v->obs_tol[k], a, b, &ovf) : (a == b ? ZERO : ONE);
            d0[x * n + y] = dc_rat_max(d0[x * n + y], d);
        }
    return ovf ? -1 : 0;
}

int dc_g_codes(const DcModule *m, int ri, DcRat *dq) {
    const DcRepr *r = &m->rep[ri]; const int *enc = m->map[r->encode].table;
    size_t n = m->car[m->mach[r->machine].states].n; int ovf = 0;
    for (size_t x = 0; x < n; x++) for (size_t y = 0; y < n; y++) {
        int a = enc[x], b = enc[y];
        dq[x * n + y] = r->tol >= 0 ? dc_tol_dist(m, r->tol, a, b, &ovf) : (a == b ? ZERO : ONE);
    }
    return ovf ? -1 : 0;
}

int dc_g_beh_ref(const DcView *v, const DcRat *d0, DcRat g, int horizon, DcRat *out) {
    size_t n = v->n, N = n * n; int ovf = 0;
    DcRat *nx = malloc((N ? N : 1) * sizeof *nx); if (!nx) return -1;
    memcpy(out, d0, N * sizeof *out);                       /* Phi(1) = alpha_0 */
    long rounds = horizon >= 0 ? horizon : (long)N + 1;     /* unbounded: exact after N rounds */
    for (long t = 0; t < rounds; t++) {
        int changed = 0;
        for (size_t x = 0; x < n; x++) for (size_t y = 0; y < n; y++) {
            DcRat best = d0[x * n + y];
            for (size_t a = 0; a < v->nact; a++) {
                DcRat s = dc_rat_mul(g, out[(size_t)v->act[a][x] * n + v->act[a][y]], &ovf);
                best = dc_rat_max(best, s);
            }
            if (dc_rat_cmp(best, out[x * n + y])) changed = 1;
            nx[x * n + y] = best;
        }
        memcpy(out, nx, N * sizeof *out);
        if (!changed && horizon < 0) break;
    }
    free(nx); return ovf ? -1 : 0;
}

/* EX1-WIDE (ours, beyond release): dc_g_beh_bfs again, for discounts whose powers g^k leave 64 bits on long words although the
 * maxima fit.  Products are exact at any width (DcQ).  With 0 <= g <= 1 and top = max d0, a pair k steps away contributes at most
 * g^k top, so the search stops once that is <= the best value found: nothing is rounded or skipped that could win.
 * A maximum that does not fit a DcRat is still an overflow (-1). */
static int beh_bfs_wide(const DcView *v, const DcRat *d0, DcRat g, int horizon, DcRat *out) {
    size_t n = v->n, N = n * n; int ovf = 0;
    if (g.n < 0 || dc_rat_cmp(g, ONE) > 0) return -1;
    int *dist = malloc((N ? N : 1) * sizeof *dist), *qu = malloc((N ? N : 1) * sizeof *qu);
    if (!dist || !qu) { free(dist); free(qu); return -1; }
    DcRat top = ZERO; for (size_t i = 0; i < N; i++) { dist[i] = -1; top = dc_rat_max(top, d0[i]); }
    DcQ qg = dc_q_from_rat(g), qtop = dc_q_from_rat(top);
    for (size_t s = 0; s < N && !ovf; s++) {
        size_t mark = dc_q_arena_mark(), h = 0, t = 0; int level = 0;
        DcQ gk = dc_q_from_rat(ONE), best = dc_q_from_rat(ZERO);
        dist[s] = 0; qu[t++] = (int)s;
        while (h < t && !ovf) {
            int p = qu[h++];
            if (dist[p] > level) {   /* breadth first: the level grows by one */
                gk = dc_q_mul(gk, qg, &ovf); level = dist[p];
                if (dc_q_cmp(dc_q_mul(gk, qtop, &ovf), best) <= 0) break;
            }
            if (!dc_rat_is_zero(d0[p])) best = dc_q_max(best, dc_q_mul(gk, dc_q_from_rat(d0[p]), &ovf));
            if (horizon >= 0 && dist[p] >= horizon) continue;
            size_t x = (size_t)p / n, y = (size_t)p % n;
            for (size_t a = 0; a < v->nact; a++) {
                size_t q = (size_t)v->act[a][x] * n + v->act[a][y];
                if (dist[q] < 0) { dist[q] = dist[p] + 1; qu[t++] = (int)q; }
            }
        }
        out[s] = dc_q_to_rat(best, &ovf);
        for (size_t i = 0; i < t; i++) dist[qu[i]] = -1;
        dc_q_arena_release(mark);
    }
    free(dist); free(qu); return ovf ? -1 : 0;
}

int dc_g_beh_bfs(const DcView *v, const DcRat *d0, DcRat g, int horizon, DcRat *out) {
    size_t n = v->n, N = n * n; int ovf = 0;
    int *dist = malloc((N ? N : 1) * sizeof *dist), *qu = malloc((N ? N : 1) * sizeof *qu);
    if (!dist || !qu) { free(dist); free(qu); return -1; }
    for (size_t i = 0; i < N; i++) dist[i] = -1;
    for (size_t s = 0; s < N && !ovf; s++) {
        /* T-M2-LARGE: dist is reset over the visited pairs only (the queue), not all N:
         * O(sum of reachable pair sets) instead of O(N^2) over all sources. */
        size_t h = 0, t = 0; dist[s] = 0; qu[t++] = (int)s; DcRat best = ZERO;
        while (h < t) {
            int p = qu[h++]; DcRat gk = ONE;
            for (int k = 0; k < dist[p]; k++) gk = dc_rat_mul(gk, g, &ovf);
            best = dc_rat_max(best, dc_rat_mul(gk, d0[p], &ovf));
            if (horizon >= 0 && dist[p] >= horizon) continue;
            size_t x = (size_t)p / n, y = (size_t)p % n;
            for (size_t a = 0; a < v->nact; a++) {
                size_t q = (size_t)v->act[a][x] * n + v->act[a][y];
                if (dist[q] < 0) { dist[q] = dist[p] + 1; qu[t++] = (int)q; }
            }
        }
        out[s] = best;
        for (size_t i = 0; i < t; i++) dist[qu[i]] = -1;
    }
    free(dist); free(qu);
    if (ovf && dc_eval_beyond_release()) return beh_bfs_wide(v, d0, g, horizon, out);   /* EX1-WIDE */
    return ovf ? -1 : 0;
}

DcRat dc_g_excess(size_t n, const DcRat *a, const DcRat *b, int *px, int *py) {
    DcRat best = ZERO; int ovf = 0; *px = *py = -1;
    for (size_t x = 0; x < n; x++) for (size_t y = 0; y < n; y++) {
        DcRat e = dc_rat_sub(a[x * n + y], b[x * n + y], &ovf);
        if (dc_rat_cmp(e, best) > 0) { best = e; *px = (int)x; *py = (int)y; }
    }
    return best;
}

DcRat dc_g_update_defect(const DcView *v, const DcRat *dq, int *px, int *py, int *pa) {
    size_t n = v->n; DcRat best = ZERO; int ovf = 0; *px = *py = *pa = -1;
    for (size_t a = 0; a < v->nact; a++)
        for (size_t x = 0; x < n; x++) for (size_t y = 0; y < n; y++) {
            DcRat e = dc_rat_sub(dq[(size_t)v->act[a][x] * n + v->act[a][y]], dq[x * n + y], &ovf);
            if (dc_rat_cmp(e, best) > 0) { best = e; *px = (int)x; *py = (int)y; *pa = (int)a; }
        }
    return best;
}

/* Clock-rate screen (spec Prop 4.8).  For each action a: the sup rate
 * s_a = max_x dq(x, T_a x) and the uniform mean rate r_a = (1/n) sum_x dq(x, T_a x).
 * When dq is a metric, d(Tx,Ty) <= d(Tx,x) + d(x,y) + d(y,Ty), so the update
 * defect is at most 2 max_a s_a.  Returns max_a s_a; fills sup[a] and mean[a]
 * when non-NULL.  Iterates states exactly as dc_g_update_defect does. */
DcRat dc_g_clock_rates(const DcView *v, const DcRat *dq, DcRat *sup, DcRat *mean, int *ovf) {
    size_t n = v->n; DcRat best = ZERO;
    for (size_t a = 0; a < v->nact; a++) {
        DcRat s = ZERO, sum = ZERO;
        for (size_t x = 0; x < n; x++) {
            DcRat d = dq[x * n + (size_t)v->act[a][x]];
            s = dc_rat_max(s, d); sum = dc_rat_add(sum, d, ovf);
        }
        if (sup) sup[a] = s;
        if (mean) mean[a] = n ? dc_rat_div(sum, dc_rat((int64_t)n, 1, ovf), ovf) : ZERO;
        best = dc_rat_max(best, s);
    }
    return best;
}

/* ---- sampled clock-rate screen (OQ2) ---- */
static uint64_t sm64(uint64_t *st) {
    uint64_t z = (*st += 0x9E3779B97F4A7C15ULL);
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL; z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL;
    return z ^ (z >> 31);
}
int dc_g_sampled_screen(size_t n, const int *cls, size_t ncoord, const int *flip,
                        uint64_t seed, long nsamples, long *hits, int *keep) {
    if (!n || !cls || !flip || !hits || !keep || nsamples <= 0) return -1;
    for (size_t i = 0; i < ncoord * n; i++) if (flip[i] < 0 || (size_t)flip[i] >= n) return -1;
    uint64_t st = seed; int kept = 0;
    for (size_t i = 0; i < ncoord; i++) hits[i] = 0;
    for (long s = 0; s < nsamples; s++) {
        uint64_t r; size_t x;
        do { r = sm64(&st); } while (r >= UINT64_MAX - UINT64_MAX % n);   /* unbiased */
        x = (size_t)(r % n);
        for (size_t i = 0; i < ncoord; i++) if (cls[flip[i * n + x]] != cls[x]) hits[i]++;
    }
    for (size_t i = 0; i < ncoord; i++) { keep[i] = hits[i] > 0; kept += keep[i]; }
    return kept;
}
