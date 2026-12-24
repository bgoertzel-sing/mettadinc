/* T-LS-MOTIVATION: differential test of the second Fourier-Motzkin routine (fm2, ops_stats.c) against step 15's fm.
 * ops_stats.c is included so both static routines are reachable.  Random small systems, a third with equalities given
 * as two opposite rows; both must give the same feasible/infeasible answer, and each model must satisfy every row. */
#include "ops_stats.c"   /* -I src/dcalc */
static unsigned long long rs = 88172645463325252ULL;
static int rnd(int n) { rs ^= rs << 13; rs ^= rs >> 7; rs ^= rs << 17; return (int)(rs % (unsigned long long)n); }
static int sat(St *s, const Con *c, int n, int nv, const DcQ *m) {
    for (int i = 0; i < n; i++) { DcQ v = c[i].k; for (int j = 0; j < nv; j++) v = qadd(s, v, qmul(s, c[i].c[j], m[j]));
        int g = dc_q_sign(v); if (c[i].strict ? g >= 0 : g > 0) return 0; }
    return 1;
}
int main(int argc, char **argv) {
    long N = argc > 1 ? atol(argv[1]) : 20000, feas = 0, inf = 0, lim = 0, bad = 0, eqs = 0;
    static St s; static Con c[32];
    for (long t = 0; t < N; t++) {
        memset(&s, 0, sizeof s); dc_q_arena_reset();
        int nv = 1 + rnd(4), n = 0, want = 1 + rnd(8);
        for (int i = 0; i < want; i++) {
            Con *r = &c[n++]; memset(r, 0, sizeof *r);
            for (int j = 0; j < ST_MAXV; j++) r->c[j] = qint(&s, j < nv && rnd(3) ? rnd(9) - 4 : 0);
            r->k = dc_q_div(qint(&s, rnd(13) - 6), qint(&s, 1 + rnd(4)), &s.ovf); r->strict = rnd(3) == 0;
            if (rnd(6) == 0) { r->strict = 0; Con *q = &c[n++]; *q = *r; eqs++;
                for (int j = 0; j < ST_MAXV; j++) q->c[j] = dc_q_sub(qint(&s, 0), r->c[j], &s.ovf);
                q->k = dc_q_sub(qint(&s, 0), r->k, &s.ovf); } }
        DcQ m1[ST_MAXV], m2[ST_MAXV]; int a = fm(&s, c, n, nv, m1), b = fm2(&s, c, n, nv, m2);
        if (a < 0 || b < 0) { lim++; continue; }
        if (a != b || (a == 1 && !sat(&s, c, n, nv, m1)) || (b == 1 && !sat(&s, c, n, nv, m2))) { if (!bad++) printf("first difference: system %ld, fm %d, fm2 %d\n", t, a, b); }
        if (a) feas++; else inf++; }
    printf("fm2_diff: %s (%ld systems: %ld feasible, %ld infeasible, %ld limits, %ld equalities, %ld differences)\n",
           bad || !feas || !inf || lim * 10 > N ? "FAIL" : "PASS", N, feas, inf, lim, eqs, bad);
    return bad || !feas || !inf || lim * 10 > N;
}
