/* WX-DPROC (t-2026-12-17-mettadinc-wx-dproc-lawmap): the DecisionProcess declaration and its requests, beyond release
 * only (MeTTaDinC DECISIONS 2026-11-30 decision 2, 2026-12-01 b).  Included by stoch.c as one translation unit (as
 * rat.c includes qrat.c), so it shares the law-leaf evaluator (WX-LAWMAP st_close / st_lawleaf), st_kant and st_env.
 * Source of every form: doc03 (docs/e0/docs/03_four_worked_examples/mettadinc_worked_examples.tex) l.2136-2160 (a
 * decision process is a stochastic machine observing the expected reward of each action; Proposition pullback),
 * the registry table l.4136-4152 and validation_bundles/ex4_market_maker/ex4_registry_patch.json (fields, requests,
 * result types).  Algorithms follow the bundle's reference model mm.py: exact policy iteration starting from the
 * first action, keeping the current action on ties, else the first maximizing action (optimize, l.150); the
 * Bellman check with the least state and first better action (check_optimal); code policies by enumeration
 * (best_through); homomorphisms (check_homomorphism); current/update witnesses (current_witness/update_witness).
 * Shapes the documents do not fix (Value/Evidence layout, certificate kinds, limits) are ours. */

#define DP_MAXS 64          /* states of a decision process (an Enum carrier or a Product of Enum carriers) */
#define DP_MAXA 8           /* actions */
#define DP_ENUM_MAX 200000  /* code policies enumerated by OptimizePolicy (Through R): |A|^codes */
typedef struct {
    char name[ST_NM]; int ns, na; Sx *st[DP_MAXS]; Sx *ac[DP_MAXA]; char scar[ST_NM];
    DcQ P[DP_MAXS][DP_MAXA][DP_MAXS], r[DP_MAXS][DP_MAXA]; DcLaw RL[DP_MAXS][DP_MAXA]; DcQ g;
    const Sx *decl;
} DpProc;
static DpProc dp_pool[2];
static char dp_why[300];
static void dp_free(DpProc *D) {
    for (int x = 0; x < D->ns; x++) { sx_free(D->st[x]); D->st[x] = NULL; for (int a = 0; a < D->na; a++) dc_law_free(&D->RL[x][a]); }
    for (int a = 0; a < D->na; a++) { sx_free(D->ac[a]); D->ac[a] = NULL; }
    D->ns = D->na = 0;
}
static int dp_fail(int rc, const char *fmt, ...) { va_list ap; va_start(ap, fmt); vsnprintf(dp_why, sizeof dp_why, fmt, ap); va_end(ap); return rc; }
/* elements of a carrier: (Enum v ..) in order, or (Product A B ..) of Enum carriers as Tuples, first component major */
static int dp_elems(const Sx *src, const Sx *cn, Sx **out, int max) {
    const Sx *cd = cn && cn->kind == SX_SYM ? st_decl(src, "Carrier", cn->text) : NULL;
    if (!cd) return dp_fail(-1, "%s is not a declared carrier", cn && cn->kind == SX_SYM ? cn->text : "?");
    const Sx *en = st_field(cd, "Enum"), *pr = st_field(cd, "Product");
    if (en) { if ((int)en->n - 1 > max) return dp_fail(-2, "carrier %s has more than %d elements (DP_MAXS)", cn->text, max);
        for (size_t k = 1; k < en->n; k++) out[k - 1] = st_canon(en->items[k]);
        return (int)en->n - 1; }
    if (pr && pr->n >= 2) {
        static Sx *comp[8][DP_MAXS]; int nc = (int)pr->n - 1, cnt[8], tot = 1;
        if (nc > 8) return dp_fail(-2, "carrier %s: a Product of more than 8 carriers", cn->text);
        for (int i = 0; i < nc; i++) {
            const Sx *ci = st_decl(src, "Carrier", pr->items[i + 1]->kind == SX_SYM ? pr->items[i + 1]->text : "");
            const Sx *ce = ci ? st_field(ci, "Enum") : NULL;
            if (!ce) { for (int j = 0; j < i; j++) for (int k = 0; k < cnt[j]; k++) sx_free(comp[j][k]); return dp_fail(-2, "carrier %s: a Product component is not an Enum carrier", cn->text); }
            cnt[i] = (int)ce->n - 1; tot *= cnt[i] ? cnt[i] : 1;
            if (tot > max || cnt[i] > DP_MAXS) { for (int j = 0; j < i; j++) for (int k = 0; k < cnt[j]; k++) sx_free(comp[j][k]); return dp_fail(-2, "carrier %s has more than %d elements (DP_MAXS)", cn->text, max); }
            for (int k = 0; k < cnt[i]; k++) comp[i][k] = st_canon(ce->items[k + 1]);
        }
        for (int t = 0; t < tot; t++) {   /* mixed radix, last component fastest */
            Sx *tu = sx_list(); sx_push(tu, sx_sym("Tuple")); int rem = t; int dig[8];
            for (int i = nc - 1; i >= 0; i--) { dig[i] = rem % cnt[i]; rem /= cnt[i]; }
            for (int i = 0; i < nc; i++) sx_push(tu, sx_copy(comp[i][dig[i]]));
            out[t] = tu;
        }
        for (int j = 0; j < nc; j++) for (int k = 0; k < cnt[j]; k++) sx_free(comp[j][k]);
        return tot;
    }
    return dp_fail(-2, "carrier %s is neither an Enum nor a Product of Enum carriers", cn->text);
}
static int dp_idx(Sx *const *el, int n, const Sx *v) { for (int i = 0; i < n; i++) if (st_veq(el[i], v)) return i; return -1; }
/* the law of (mapref arg): mapref a map name (or a Families instance fam-inst-N); WX-LAWMAP evaluates the call */
static int dp_law_at(const Sx *src, const Sx *mapref, const Sx *arg, DcLaw *L, int *ovf) {
    Sx *call = sx_list(); sx_push(call, sx_copy(mapref)); sx_push(call, sx_copy(arg));
    st_law_src = src; st_mc_why[0] = 0; st_law_mapcall = 0; st_law_uwhy[0] = 0;
    Sx *c = st_close(call, 0); sx_free(call);
    if (!c) return dp_fail(-2, "%s", st_mc_why);
    char why[160] = ""; dc_law_init(L);
    int rc = dc_law_eval(c, st_lawleaf, NULL, L, ovf, why, sizeof why); sx_free(c);
    if (rc) { dc_law_free(L); dc_law_init(L); return st_law_mapcall ? dp_fail(-2, "%s", st_law_uwhy) : dp_fail(-1, "%s", why); }
    return 0;
}
/* the value of (mapref arg) for a deterministic map (policies, encodings, arrows) */
static Sx *dp_val_at(const Sx *src, const Sx *mapref, const Sx *arg) {
    Sx *call = sx_list(); sx_push(call, sx_copy(mapref)); sx_push(call, sx_copy(arg));
    st_law_src = src; st_mc_why[0] = 0;
    Sx *c = st_close(call, 0); sx_free(call);
    if (!c) { dp_fail(-2, "%s", st_mc_why); return NULL; }
    Sx *v = st_canon(c); sx_free(c); return v;
}
static Sx *dp_tuple2(const Sx *a, const Sx *b) { Sx *t = sx_list(); sx_push(t, sx_sym("Tuple")); sx_push(t, sx_copy(a)); sx_push(t, sx_copy(b)); return t; }
static int dp_load(const Sx *src, const char *nm, DpProc *D, int *ovf) {   /* 0 ok, -1 InvalidInput, -2 Unsupported (dp_why) */
    dp_free(D); memset(D->name, 0, sizeof D->name);
    const Sx *d = nm ? st_decl(src, "DecisionProcess", nm) : NULL;
    if (!d) return dp_fail(-1, "%s names no DecisionProcess", nm ? nm : "?");
    D->decl = d; snprintf(D->name, ST_NM, "%s", nm);
    const Sx *sf = st_field(d, "States"), *af = st_field(d, "Actions"), *kf = st_field(d, "Kernel"), *rf = st_field(d, "RewardLaw"), *df = st_field(d, "Discount");
    if (!sf || sf->n != 2 || !af || af->n != 2 || !kf || kf->n != 2 || !rf || rf->n != 2 || !df || df->n != 2)
        return dp_fail(-1, "DecisionProcess %s needs (States S) (Actions A) (Kernel K) (RewardLaw R) (Discount g)", nm);
    if (kf->items[1]->kind != SX_SYM || rf->items[1]->kind != SX_SYM)
        return dp_fail(-2, "DecisionProcess %s: Kernel and RewardLaw must name a map or a map instance the Families library specialises", nm);
    if (st_rat(df->items[1], &D->g) || dc_q_sign(D->g) < 0 || dc_q_cmp(D->g, dc_q(1, 1, ovf)) >= 0)
        return dp_fail(-2, "DecisionProcess %s: the discount must be a rational in [0, 1) (an undiscounted process is outside this step)", nm);
    int ns = dp_elems(src, sf->items[1], D->st, DP_MAXS); if (ns < 0) return ns;
    D->ns = ns; snprintf(D->scar, ST_NM, "%s", sf->items[1]->text);
    int na = dp_elems(src, af->items[1], D->ac, DP_MAXA);
    if (na < 0) return na == -2 && strstr(dp_why, "more than") ? dp_fail(-2, "DecisionProcess %s has more than %d actions (DP_MAXA)", nm, DP_MAXA) : na;
    D->na = na;
    for (int a = 0; a < na; a++) if (D->ac[a]->kind != SX_SYM) return dp_fail(-1, "DecisionProcess %s: actions must be symbols", nm);
    for (int x = 0; x < ns; x++) for (int a = 0; a < na; a++) {
        Sx *arg = dp_tuple2(D->st[x], D->ac[a]); DcLaw L; char *xs = sx_print(arg);
        int rc = dp_law_at(src, kf->items[1], arg, &L, ovf);
        if (rc) { char w[640]; snprintf(w, sizeof w, "kernel of %s at %.60s: %s", nm, xs, dp_why); free(xs); sx_free(arg); return dp_fail(rc, "%s", w); }
        for (int y = 0; y < ns; y++) D->P[x][a][y] = dc_q(0, 1, ovf);
        DcQ sum = dc_q(0, 1, ovf);
        for (size_t i = 0; i < L.n; i++) { int y = dp_idx(D->st, ns, L.val[i]);
            if (y < 0) { char *vs = sx_print(L.val[i]); dp_fail(-1, "kernel of %s at %.60s gives %.60s, outside the states %s", nm, xs, vs, D->scar); free(vs); free(xs); sx_free(arg); dc_law_free(&L); return -1; }
            D->P[x][a][y] = dc_q_add(D->P[x][a][y], L.m[i], ovf); sum = dc_q_add(sum, L.m[i], ovf); }
        dc_law_free(&L);
        if (dc_q_cmp(sum, dc_q(1, 1, ovf))) { dp_fail(-1, "kernel of %s at %.60s: the masses do not sum to 1", nm, xs); free(xs); sx_free(arg); return -1; }
        rc = dp_law_at(src, rf->items[1], arg, &D->RL[x][a], ovf);
        if (rc) { char w[640]; snprintf(w, sizeof w, "reward law of %s at %.60s: %s", nm, xs, dp_why); free(xs); sx_free(arg); return dp_fail(rc, "%s", w); }
        if (dc_law_expect(&D->RL[x][a], &D->r[x][a], ovf)) { dp_fail(-1, "reward law of %s at %.60s: a value is not a rational", nm, xs); free(xs); sx_free(arg); return -1; }
        free(xs); sx_free(arg);
    }
    return *ovf ? dp_fail(-2, "exact rational limit (bignum memory cap)") : 0;
}
/* ---- exact linear algebra: V = r_pi + g P_pi V by Gaussian elimination over the rationals ---- */
static int dp_eval(const DpProc *D, const int *pol, DcQ *V, int *ovf) {
    static DcQ A[DP_MAXS][DP_MAXS + 1]; int n = D->ns;
    for (int x = 0; x < n; x++) { for (int y = 0; y <= n; y++) A[x][y] = dc_q(x == y, 1, ovf);
        int a = pol[x]; A[x][n] = D->r[x][a];
        for (int y = 0; y < n; y++) A[x][y] = dc_q_sub(A[x][y], dc_q_mul(D->g, D->P[x][a][y], ovf), ovf); }
    for (int c = 0; c < n; c++) {
        int p = -1; for (int r = c; r < n && p < 0; r++) if (!dc_q_is_zero(A[r][c])) p = r;
        if (p < 0) return -1;
        if (p != c) for (int j = 0; j <= n; j++) { DcQ t = A[c][j]; A[c][j] = A[p][j]; A[p][j] = t; }
        for (int r = 0; r < n; r++) if (r != c && !dc_q_is_zero(A[r][c])) {
            DcQ f = dc_q_div(A[r][c], A[c][c], ovf);
            for (int j = c; j <= n; j++) A[r][j] = dc_q_sub(A[r][j], dc_q_mul(f, A[c][j], ovf), ovf); }
        if (*ovf) return -1;
    }
    for (int x = 0; x < n; x++) V[x] = dc_q_div(A[x][n], A[x][x], ovf);
    return *ovf ? -1 : 0;
}
static DcQ dp_q(const DpProc *D, const DcQ *V, int x, int a, int *ovf) {
    DcQ s = dc_q(0, 1, ovf);
    for (int y = 0; y < D->ns; y++) if (!dc_q_is_zero(D->P[x][a][y])) s = dc_q_add(s, dc_q_mul(D->P[x][a][y], V[y], ovf), ovf);
    return dc_q_add(D->r[x][a], dc_q_mul(D->g, s, ovf), ovf);
}
static int dp_optimize(const DpProc *D, int *pol, DcQ *V, int *rounds, int *ovf) {   /* mm.py optimize */
    for (int x = 0; x < D->ns; x++) pol[x] = 0;
    for (*rounds = 1; *rounds <= 1000; (*rounds)++) {
        if (dp_eval(D, pol, V, ovf)) return -1;
        int ch = 0;
        for (int x = 0; x < D->ns; x++) {
            DcQ q[DP_MAXA], best; for (int a = 0; a < D->na; a++) { q[a] = dp_q(D, V, x, a, ovf); best = a ? dc_q_max(best, q[a]) : q[a]; }
            if (dc_q_cmp(q[pol[x]], best)) { int a = 0; while (dc_q_cmp(q[a], best)) a++; pol[x] = a; ch = 1; }
        }
        if (*ovf) return -1;
        if (!ch) return 0;
    }
    return -1;
}
static DcQ dp_start(const DpProc *D, const DcQ *mu, const DcQ *V, int *ovf) {
    DcQ s = dc_q(0, 1, ovf); for (int x = 0; x < D->ns; x++) if (!dc_q_is_zero(mu[x])) s = dc_q_add(s, dc_q_mul(mu[x], V[x], ovf), ovf); return s;
}
/* (Under P): a declared Measure on the process states */
static int dp_measure(const Sx *src, const DpProc *D, const Sx *u, DcQ *mu, int *ovf) {
    const Sx *d = u && u->n == 2 && u->items[1]->kind == SX_SYM ? st_decl(src, "Measure", u->items[1]->text) : NULL, *ms = d ? st_field(d, "Masses") : NULL, *on = d ? st_field(d, "On") : NULL;
    if (!ms || !on || !sx_is_sym(on->items[1], D->scar)) return dp_fail(-1, "(Under P) must name a Measure on the states %s of %s", D->scar, D->name);
    DcQ sum = dc_q(0, 1, ovf); for (int x = 0; x < D->ns; x++) mu[x] = dc_q(0, 1, ovf);
    for (size_t k = 1; k < ms->n; k++) { const Sx *e = ms->items[k]; DcQ w;
        int x = e->kind == SX_LIST && e->n == 2 ? dp_idx(D->st, D->ns, e->items[0]) : -1;
        if (x < 0 || st_rat(e->items[1], &w) || dc_q_sign(w) < 0) return dp_fail(-1, "Measure %s: a mass is not a non-negative rational on a state of %s", u->items[1]->text, D->scar);
        mu[x] = dc_q_add(mu[x], w, ovf); sum = dc_q_add(sum, w, ovf); }
    if (dc_q_cmp(sum, dc_q(1, 1, ovf))) return dp_fail(-1, "Measure %s: the masses do not sum to 1", u->items[1]->text);
    return 0;
}
/* (Policy p): a declared map from the states to the actions */
static int dp_policy(const Sx *src, const DpProc *D, const Sx *pf, int *pol) {
    if (!pf || pf->n != 2 || pf->items[1]->kind != SX_SYM || !st_decl(src, "Map", pf->items[1]->text)) return dp_fail(-1, "(Policy p) must name a declared map from %s to the actions of %s", D->scar, D->name);
    for (int x = 0; x < D->ns; x++) {
        Sx *v = dp_val_at(src, pf->items[1], D->st[x]); if (!v) return dp_fail(-2, "policy %s: %s", pf->items[1]->text, st_mc_why);
        pol[x] = dp_idx(D->ac, D->na, v);
        if (pol[x] < 0) { char *vs = sx_print(v); dp_fail(-1, "policy %s gives %.60s, not an action of %s", pf->items[1]->text, vs, D->name); free(vs); sx_free(v); return -1; }
        sx_free(v);
    }
    return 0;
}
/* a representation (Representation R (Of D) (Encode e)): code index per state; codes in the order of e's To carrier
 * when it is an Enum carrier, else first appearance */
static int dp_codes(const Sx *src, const DpProc *D, const char *rn, int *code, Sx **cv, int *nc) {
    const Sx *d = rn ? st_decl(src, "Representation", rn) : NULL, *of = d ? st_field(d, "Of") : NULL, *en = d ? st_field(d, "Encode") : NULL;
    if (!d || !of || !en || en->n != 2 || !sx_is_sym(of->items[1], D->name)) return dp_fail(-1, "%s names no Representation of %s with (Encode e)", rn ? rn : "?", D->name);
    Sx *vals[DP_MAXS]; *nc = 0;
    for (int x = 0; x < D->ns; x++) { vals[x] = dp_val_at(src, en->items[1], D->st[x]);
        if (!vals[x]) { for (int j = 0; j < x; j++) sx_free(vals[j]); return dp_fail(-2, "encoding of %s: %s", rn, st_mc_why); } }
    const Sx *md = en->items[1]->kind == SX_SYM ? st_decl(src, "Map", en->items[1]->text) : NULL, *to = md ? st_field(md, "To") : NULL;
    Sx *tel[DP_MAXS]; int nt = to && to->n == 2 ? dp_elems(src, to->items[1], tel, DP_MAXS) : -1;
    if (nt > 0) { for (int k = 0; k < nt; k++) { if (dp_idx(vals, D->ns, tel[k]) >= 0) cv[(*nc)++] = tel[k]; else sx_free(tel[k]); } }
    for (int x = 0; x < D->ns; x++) if (dp_idx(cv, *nc, vals[x]) < 0) cv[(*nc)++] = sx_copy(vals[x]);
    for (int x = 0; x < D->ns; x++) { code[x] = dp_idx(cv, *nc, vals[x]); sx_free(vals[x]); }
    return 0;
}
/* output helpers */
static Sx *dp_kv(const Sx *k, Sx *v) { Sx *l = sx_list(); sx_push(l, sx_copy(k)); sx_push(l, v); return l; }
static Sx *dp_vtab(const char *head, const DpProc *D, const DcQ *V) { Sx *t = dc_form(head, NULL); for (int x = 0; x < D->ns; x++) sx_push(t, dp_kv(D->st[x], st_rsx(V[x]))); return t; }
static Sx *dp_ptab(const DpProc *D, const int *pol) { Sx *t = dc_form("Policy", NULL); for (int x = 0; x < D->ns; x++) sx_push(t, dp_kv(D->st[x], sx_copy(D->ac[pol[x]]))); return t; }
static Sx *dp_qtab(const DpProc *D, const DcQ *V, int *ovf) {
    Sx *t = dc_form("QValues", NULL);
    for (int x = 0; x < D->ns; x++) { Sx *row = sx_list(); sx_push(row, sx_copy(D->st[x]));
        for (int a = 0; a < D->na; a++) sx_push(row, dp_kv(D->ac[a], st_rsx(dp_q(D, V, x, a, ovf))));
        sx_push(t, row); }
    return t;
}
/* ---- homomorphisms (mm.py check_homomorphism): rewards preserved, pushed rows equal, same action labels ---- */
typedef struct { int kind; int x, a, z; DcQ u, v; } DpWit;   /* kind 1 reward, 2 row; 0 none */
static int dp_homo(const DpProc *S, const DpProc *T, const int *h, DpWit *w, int *ovf) {
    w->kind = 0;
    for (int x = 0; x < S->ns; x++) for (int a = 0; a < S->na; a++) {
        if (dc_q_cmp(S->r[x][a], T->r[h[x]][a])) { w->kind = 1; w->x = x; w->a = a; w->u = S->r[x][a]; w->v = T->r[h[x]][a]; return 1; }
        DcQ px[DP_MAXS]; for (int z = 0; z < T->ns; z++) px[z] = dc_q(0, 1, ovf);
        for (int y = 0; y < S->ns; y++) px[h[y]] = dc_q_add(px[h[y]], S->P[x][a][y], ovf);
        for (int z = 0; z < T->ns; z++) if (dc_q_cmp(px[z], T->P[h[x]][a][z])) { w->kind = 2; w->x = x; w->a = a; w->z = z; w->u = px[z]; w->v = T->P[h[x]][a][z]; return 1; }
    }
    return 0;
}
static Sx *dp_homo_wit(const DpProc *S, const DpProc *T, const DpWit *w) {
    if (w->kind == 1) return dc_form("Witness", dc_form("Reward", NULL), dc_form("State", sx_copy(S->st[w->x]), NULL), dc_form("Action", sx_copy(S->ac[w->a]), NULL),
        dc_form("Rewards", st_rsx(w->u), st_rsx(w->v), NULL), NULL);
    return dc_form("Witness", dc_form("Row", NULL), dc_form("State", sx_copy(S->st[w->x]), NULL), dc_form("Action", sx_copy(S->ac[w->a]), NULL),
        dc_form("Successor", sx_copy(T->st[w->z]), NULL), dc_form("Masses", st_rsx(w->u), st_rsx(w->v), NULL), NULL);
}
/* an AbstractionMap between two decision processes: loads both, h per state; -1/-2 with dp_why */
static int dp_arrow(const Sx *src, const char *an, DpProc *S, DpProc *T, int *h, const Sx **hm, int *ovf) {
    const Sx *d = an ? st_decl(src, "AbstractionMap", an) : NULL, *sf = d ? st_field(d, "Source") : NULL, *tf = d ? st_field(d, "Target") : NULL, *mf = d ? st_field(d, "Map") : NULL;
    if (!d || !sf || !tf || !mf || mf->n != 2) return dp_fail(-1, "%s names no AbstractionMap with Source, Target and Map", an ? an : "?");
    int rc = dp_load(src, st_name(sf, 1), S, ovf); if (rc) return rc;
    rc = dp_load(src, st_name(tf, 1), T, ovf); if (rc) return rc;
    if (S->na != T->na) return dp_fail(-1, "AbstractionMap %s: source and target have different actions", an);
    for (int a = 0; a < S->na; a++) if (!sx_equal(S->ac[a], T->ac[a])) return dp_fail(-1, "AbstractionMap %s: source and target have different actions", an);
    *hm = mf->items[1];
    for (int x = 0; x < S->ns; x++) { Sx *v = dp_val_at(src, mf->items[1], S->st[x]);
        if (!v) return dp_fail(-2, "AbstractionMap %s: %s", an, st_mc_why);
        h[x] = dp_idx(T->st, T->ns, v);
        if (h[x] < 0) { char *vs = sx_print(v); dp_fail(-1, "AbstractionMap %s maps a state to %.60s, outside the target states", an, vs); free(vs); sx_free(v); return -1; }
        sx_free(v); }
    return 0;
}
static int dp_has(const Sx *src) { for (size_t i = 2; src && i < src->n; i++) if (sx_head_is(src->items[i], "DecisionProcess")) return 1; return 0; }
static int dp_isproc(const Sx *src, const char *nm) { return nm && st_decl(src, "DecisionProcess", nm); }
static const char *dp_repr_of(const Sx *src, const char *rn) { const Sx *d = rn ? st_decl(src, "Representation", rn) : NULL; return d ? st_name(st_field(d, "Of"), 1) : NULL; }
#define DP_ERR(m, head, rc) ((rc) == -1 ? dc_invalid(m, "%s: %s", head, dp_why) : dc_unsupported(m, "%s: %s", head, dp_why))
#define DP_OVF(m, head) dc_unsupported(m, "%s: exact rational limit (bignum memory cap or division by zero)", head)
static Sx *dp_req_with(DcModule *m, const Sx *q, const char *head, DpProc *D, const DcQ *mu, int *ovf);
static Sx *dp_req_machine(DcModule *m, const Sx *q, const char *head, int *ovf);
static Sx *dp_req_average(DcModule *m, const Sx *q, const char *head, int *ovf);
/* NULL: not a decision-process request; the stochastic backend answers it */
static Sx *st_req_dproc(DcRun *r, const Sx *q, const char *head) {
    DcModule *m = r->m; const Sx *src = m->source; int ovf = 0; const char *a1 = st_name(q, 1);
    DpProc *D = &dp_pool[0], *E = &dp_pool[1]; int rc;
    if ((!strcmp(head, "OptimizePolicy") || !strcmp(head, "EvaluatePolicy") || !strcmp(head, "CheckOptimal")) && dp_isproc(src, a1)) {
        if ((rc = dp_load(src, a1, D, &ovf))) return DP_ERR(m, head, rc);
        static int pol[DP_MAXS]; static DcQ V[DP_MAXS], mu[DP_MAXS];
        if (!strcmp(head, "CheckOptimal")) {
            for (size_t i = 2; i < q->n; i++) if (!sx_head_is(q->items[i], "Policy")) return dc_invalid(m, "%s: takes only (Policy p)", head);
            if ((rc = dp_policy(src, D, st_opt(q, "Policy"), pol))) return DP_ERR(m, head, rc);
            if (dp_eval(D, pol, V, &ovf)) return DP_OVF(m, head);
            int wx = -1, wa = -1; DcQ qp = dc_q(0, 1, &ovf), qa = qp;
            for (int x = 0; x < D->ns && wx < 0; x++) { qp = dp_q(D, V, x, pol[x], &ovf);
                for (int a = 0; a < D->na && wx < 0; a++) { DcQ t = dp_q(D, V, x, a, &ovf); if (dc_q_cmp(t, qp) > 0) { wx = x; wa = a; qa = t; } } }
            if (ovf) return DP_OVF(m, head);
            Sx *val = dc_form("Value", dc_form("Optimal", dc_sym(wx < 0 ? "True" : "False"), NULL), dp_vtab("Values", D, V), dp_qtab(D, V, &ovf), NULL);
            if (wx >= 0) sx_push(val, dc_form("Witness", dc_form("State", sx_copy(D->st[wx]), NULL), dc_form("PolicyAction", sx_copy(D->ac[pol[wx]]), st_rsx(qp), NULL),
                dc_form("BetterAction", sx_copy(D->ac[wa]), st_rsx(qa), NULL), NULL));
            Sx *ev = dc_form("Evidence", dc_form("Certificate", dc_form("Kind", dc_sym("BellmanCheck"), NULL), dc_form("Discount", st_rsx(D->g), NULL), NULL), NULL);
            if (ovf) { sx_free(val); sx_free(ev); return DP_OVF(m, head); }
            return st_env(m, wx < 0 ? VERDICT_HOLDS : VERDICT_FAILS, q, "DecisionProcess", a1, val, ev, NULL);
        }
        if ((rc = dp_measure(src, D, st_opt(q, "Under"), mu, &ovf))) return DP_ERR(m, head, rc);
        const Sx *th = st_opt(q, "Through");
        if (!strcmp(head, "OptimizePolicy")) {
            for (size_t i = 2; i < q->n; i++) if (!sx_head_is(q->items[i], "Under") && !sx_head_is(q->items[i], "Through")) return dc_invalid(m, "%s: takes (Through R) and (Under P)", head);
            if (!th) {
                int rounds; if (dp_optimize(D, pol, V, &rounds, &ovf)) return DP_OVF(m, head);
                DcQ v = dp_start(D, mu, V, &ovf);
                Sx *val = dc_form("Value", dc_form("Optimum", st_rsx(v), NULL), dp_ptab(D, pol), dp_vtab("Values", D, V), NULL);
                Sx *ev = dc_form("Evidence", dc_form("Certificate", dc_form("Kind", dc_sym("BellmanPolicyIteration"), NULL), dc_form("Rounds", dc_int(rounds), NULL),
                    dc_form("Discount", st_rsx(D->g), NULL), dp_qtab(D, V, &ovf), NULL), NULL);
                if (ovf) { sx_free(val); sx_free(ev); return DP_OVF(m, head); }
                return st_env(m, VERDICT_HOLDS, q, "DecisionProcess", a1, val, ev, NULL);
            }
            static int code[DP_MAXS]; static Sx *cv[DP_MAXS]; int nc = 0;
            if ((rc = dp_codes(src, D, st_name(th, 1), code, cv, &nc))) return DP_ERR(m, head, rc);
            double tot = 1; for (int c = 0; c < nc; c++) tot *= D->na;
            if (tot > DP_ENUM_MAX) { for (int c = 0; c < nc; c++) sx_free(cv[c]); return dc_unsupported(m, "%s: more than %d code policies (DP_ENUM_MAX)", head, DP_ENUM_MAX); }
            int cp[DP_MAXS], bcp[DP_MAXS], have = 0; DcQ best = dc_q(0, 1, &ovf); static DcQ BV[DP_MAXS];
            for (long t = 0; t < (long)tot; t++) {   /* itertools.product order: the last code fastest */
                long rem = t; for (int c = nc - 1; c >= 0; c--) { cp[c] = (int)(rem % D->na); rem /= D->na; }
                for (int x = 0; x < D->ns; x++) pol[x] = cp[code[x]];
                size_t mk = dc_q_arena_mark();
                if (dp_eval(D, pol, V, &ovf)) { for (int c = 0; c < nc; c++) sx_free(cv[c]); return DP_OVF(m, head); }
                DcQ v = dp_start(D, mu, V, &ovf);
                if (!have || dc_q_cmp(v, best) > 0) { have = 1; memcpy(bcp, cp, sizeof cp); best = v; memcpy(BV, V, sizeof(DcQ) * D->ns); }
                else dc_q_arena_release(mk);
            }
            Sx *pl = dc_form("Policy", NULL); for (int c = 0; c < nc; c++) sx_push(pl, dp_kv(cv[c], sx_copy(D->ac[bcp[c]])));
            Sx *val = dc_form("Value", dc_form("Optimum", st_rsx(best), NULL), pl, dp_vtab("Values", D, BV), NULL);
            Sx *ev = dc_form("Evidence", dc_form("Certificate", dc_form("Kind", dc_sym("ExhaustiveCodePolicies"), NULL), dc_form("Through", sx_copy(th->items[1]), NULL),
                dc_form("Codes", dc_int(nc), NULL), dc_form("Policies", dc_int((long)tot), NULL), NULL), NULL);
            for (int c = 0; c < nc; c++) sx_free(cv[c]);
            if (ovf) { sx_free(val); sx_free(ev); return DP_OVF(m, head); }
            return st_env(m, VERDICT_HOLDS, q, "DecisionProcess", a1, val, ev, NULL);
        }
        /* EvaluatePolicy: exactly one of With and Policy */
        const Sx *wf = st_opt(q, "With"), *pf = st_opt(q, "Policy");
        if ((wf != NULL) == (pf != NULL)) return dc_invalid(m, "%s: exactly one of (With O) and (Policy p)", head);
        if (wf) return dp_req_with(m, q, head, D, mu, &ovf);
        if (th) return dc_unsupported(m, "%s: (Policy p) with (Through R) is outside this step (ours)", head);
        if ((rc = dp_policy(src, D, pf, pol))) return DP_ERR(m, head, rc);
        if (dp_eval(D, pol, V, &ovf)) return DP_OVF(m, head);
        DcQ v = dp_start(D, mu, V, &ovf);
        Sx *val = dc_form("Value", dc_form("PolicyValue", st_rsx(v), NULL), dp_vtab("Values", D, V), NULL);
        Sx *ev = dc_form("Evidence", dc_form("Certificate", dc_form("Kind", dc_sym("ExactPolicyEvaluation"), NULL), dc_form("Policy", sx_copy(pf->items[1]), NULL),
            dc_form("Discount", st_rsx(D->g), NULL), NULL), NULL);
        if (ovf) { sx_free(val); sx_free(ev); return DP_OVF(m, head); }
        return st_env(m, VERDICT_HOLDS, q, "DecisionProcess", a1, val, ev, NULL);
    }
    if ((!strcmp(head, "PullbackPolicy") || !strcmp(head, "CheckAbstractionMap")) && a1 && st_decl(src, "AbstractionMap", a1)
        && dp_isproc(src, st_name(st_field(st_decl(src, "AbstractionMap", a1), "Source"), 1))) {
        static int h[DP_MAXS]; const Sx *hm = NULL;
        if ((rc = dp_arrow(src, a1, D, E, h, &hm, &ovf))) return DP_ERR(m, head, rc);
        DpWit w; int bad = dp_homo(D, E, h, &w, &ovf);
        int seen[DP_MAXS] = {0}, surj = 1; for (int x = 0; x < D->ns; x++) seen[h[x]] = 1; for (int z = 0; z < E->ns; z++) if (!seen[z]) surj = 0;
        if (ovf) return DP_OVF(m, head);
        if (!strcmp(head, "CheckAbstractionMap")) {
            for (size_t i = 2; i < q->n; i++) return dc_invalid(m, "%s: takes no arguments here", head);
            Sx *val = dc_form("Value", dc_form("Kind", dc_sym(bad ? "None" : surj ? "Quotient" : "Homomorphism"), NULL), NULL);
            if (bad) sx_push(val, dp_homo_wit(D, E, &w));
            Sx *ev = dc_form("Evidence", dc_form("Certificate", dc_form("Kind", dc_sym("DecisionProcessHomomorphism"), NULL), dc_form("Map", sx_copy(hm), NULL),
                dc_form("Surjective", dc_sym(surj ? "True" : "False"), NULL), NULL), NULL);
            return st_env(m, bad ? VERDICT_FAILS : VERDICT_HOLDS, q, "AbstractionMap", a1, val, ev, NULL);
        }
        for (size_t i = 2; i < q->n; i++) if (!sx_head_is(q->items[i], "Policy")) return dc_invalid(m, "%s: takes only (Policy p)", head);
        static int pi[DP_MAXS], pb[DP_MAXS]; static DcQ VN[DP_MAXS], VM[DP_MAXS];
        if ((rc = dp_policy(src, E, st_opt(q, "Policy"), pi))) return DP_ERR(m, head, rc);
        if (bad) { Sx *val = dc_form("Value", dp_homo_wit(D, E, &w), NULL);
            Sx *ev = dc_form("Evidence", dc_form("Certificate", dc_form("Kind", dc_sym("DecisionProcessHomomorphism"), NULL), dc_form("Map", sx_copy(hm), NULL), NULL), NULL);
            return st_env(m, VERDICT_FAILS, q, "AbstractionMap", a1, val, ev, NULL); }
        for (int x = 0; x < D->ns; x++) pb[x] = pi[h[x]];
        if (dp_eval(E, pi, VN, &ovf) || dp_eval(D, pb, VM, &ovf)) return DP_OVF(m, head);
        for (int x = 0; x < D->ns; x++) if (dc_q_cmp(VM[x], VN[h[x]])) return dc_unsupported(m, "%s: internal check failed: the pulled-back values differ from the target values at a state", head);
        int opt = 1; for (int z = 0; z < E->ns && opt; z++) { DcQ qp = dp_q(E, VN, z, pi[z], &ovf); for (int a = 0; a < E->na && opt; a++) if (dc_q_cmp(dp_q(E, VN, z, a, &ovf), qp) > 0) opt = 0; }
        if (ovf) return DP_OVF(m, head);
        Sx *val = dc_form("Value", dp_ptab(D, pb), dp_vtab("Values", D, VM), dc_form("OptimalForSource", dc_sym(surj && opt ? "True" : "Unknown"), NULL), NULL);
        Sx *ev = dc_form("Evidence", dc_form("Certificate", dc_form("Kind", dc_sym("PolicyPullback"), NULL), dc_form("Map", sx_copy(hm), NULL),
            dc_form("Surjective", dc_sym(surj ? "True" : "False"), NULL), dc_form("TargetPolicyOptimal", dc_sym(opt ? "True" : "False"), NULL), NULL), NULL);
        return st_env(m, VERDICT_HOLDS, q, "AbstractionMap", a1, val, ev, NULL);
    }
    Sx *x = dp_req_machine(m, q, head, &ovf); if (x) return x;
    return dp_req_average(m, q, head, &ovf);
}
/* ---- the machine reading (doc03 l.2141-2152; registry: "one query (reward a) per action in declaration order, so
 * InduceExact, CheckUpdates, MeasureBehavioral and CheckAbstractionMap apply to it unchanged") ---- */
#define DP_BEH_MAXS 24      /* MeasureBehavioral: states (pairs are the unknowns of the exact linear solve) */
#define DP_BEH_ROUNDS 60    /* strategy-iteration rounds before Unsupported */
static DcQ dp_d0(const DpProc *D, int x, int y, int *ovf) {   /* reward-query distance: max over actions of min(1, |r - r'|) */
    DcQ m = dc_q(0, 1, ovf), one = dc_q(1, 1, ovf);
    for (int a = 0; a < D->na; a++) m = dc_q_max(m, dc_q_min(one, dc_q_abs(dc_q_sub(D->r[x][a], D->r[y][a], ovf))));
    return m;
}
static int dp_values_tol(const Sx *src, const DpProc *D) {   /* (Values T): T a Tolerance with (OneMinusAbsoluteDifference) */
    const Sx *vf = st_field(D->decl, "Values"), *td = vf && vf->n == 2 && vf->items[1]->kind == SX_SYM ? st_decl(src, "Tolerance", vf->items[1]->text) : NULL;
    return td && st_field(td, "OneMinusAbsoluteDifference") != NULL;
}
/* exact behavioral pseudometric d = max(d0, g max_a W_d(P(x,a), P(y,a))) by strategy iteration (ours): fix per pair the
 * binding term (d0, or the first maximizing action with an optimal coupling under the current d), solve the linear
 * system exactly, repeat until the strategy is stable; the answer is then re-checked as an exact fixed point */
static int dp_behav(const DpProc *D, DcQ g, DcQ (*d)[ST_MAXE], int *bind, int *rounds, int *ovf) {
    int n = D->ns, np = n * (n - 1) / 2; static int pid[ST_MAXE][ST_MAXE]; static DcQ cpl[DP_BEH_MAXS * DP_BEH_MAXS / 2][DP_BEH_MAXS][DP_BEH_MAXS];
    static DcQ A[DP_BEH_MAXS * DP_BEH_MAXS / 2][DP_BEH_MAXS * DP_BEH_MAXS / 2 + 1], d0[ST_MAXE][ST_MAXE];
    int k = 0; for (int x = 0; x < n; x++) { pid[x][x] = -1; for (int y = x + 1; y < n; y++) { pid[x][y] = pid[y][x] = k++; } }
    for (int x = 0; x < n; x++) for (int y = 0; y < n; y++) { d0[x][y] = x == y ? dc_q(0, 1, ovf) : dp_d0(D, x, y, ovf); d[x][y] = d0[x][y]; }
    for (*rounds = 1; *rounds <= DP_BEH_ROUNDS; (*rounds)++) {
        int stable = 1;
        for (int x = 0; x < n; x++) for (int y = x + 1; y < n; y++) {
            int p = pid[x][y], ba = -1; DcQ best = dc_q(0, 1, ovf), w;
            for (int a = 0; a < D->na; a++) { if (st_kant(n, D->P[x][a], D->P[y][a], d, &w, ovf)) return -1;
                w = dc_q_mul(g, w, ovf);
                if (ba < 0 || dc_q_cmp(w, best) > 0) { ba = a; best = w; for (int u = 0; u < n; u++) for (int v = 0; v < n; v++) cpl[p][u][v] = g_kf[u][v]; } }
            int nb = dc_q_cmp(d0[x][y], best) >= 0 ? -1 : ba;
            DcQ t = nb < 0 ? d0[x][y] : best;
            if (dc_q_cmp(t, d[x][y])) stable = 0;
            bind[p] = nb;
        }
        if (*ovf) return -1;
        if (stable) return 0;   /* d = T(d) exactly: the unique fixed point (T is a g-contraction for g < 1) */
        for (int p = 0; p < np; p++) for (int j = 0; j <= np; j++) A[p][j] = dc_q(j == p, 1, ovf);
        for (int x = 0; x < n; x++) for (int y = x + 1; y < n; y++) { int p = pid[x][y];
            if (bind[p] < 0) { A[p][np] = d0[x][y]; continue; }
            for (int u = 0; u < n; u++) for (int v = 0; v < n; v++) if (u != v && !dc_q_is_zero(cpl[p][u][v]))
                A[p][pid[u][v]] = dc_q_sub(A[p][pid[u][v]], dc_q_mul(g, cpl[p][u][v], ovf), ovf); }
        for (int c = 0; c < np; c++) {
            int pv = -1; for (int r = c; r < np && pv < 0; r++) if (!dc_q_is_zero(A[r][c])) pv = r;
            if (pv < 0) return -2;
            if (pv != c) for (int j = 0; j <= np; j++) { DcQ t = A[c][j]; A[c][j] = A[pv][j]; A[pv][j] = t; }
            for (int r = 0; r < np; r++) if (r != c && !dc_q_is_zero(A[r][c])) { DcQ f = dc_q_div(A[r][c], A[c][c], ovf);
                for (int j = c; j <= np; j++) if (!dc_q_is_zero(A[c][j])) A[r][j] = dc_q_sub(A[r][j], dc_q_mul(f, A[c][j], ovf), ovf); }
            if (*ovf) return -1;
        }
        for (int x = 0; x < n; x++) for (int y = x + 1; y < n; y++) { int p = pid[x][y]; d[x][y] = d[y][x] = dc_q_div(A[p][np], A[p][p], ovf); }
    }
    return -2;
}
static Sx *dp_req_machine(DcModule *m, const Sx *q, const char *head, int *ovf) {
    const Sx *src = m->source; const char *a1 = st_name(q, 1), *of = dp_repr_of(src, a1);
    if (!(!strcmp(head, "InduceExact") || !strcmp(head, "CheckUpdates") || !strcmp(head, "MeasureBehavioral")) || !dp_isproc(src, of)) return NULL;
    DpProc *D = &dp_pool[0]; int rc; static int code[DP_MAXS]; static Sx *cv[DP_MAXS]; int nc = 0;
    if ((rc = dp_load(src, of, D, ovf))) return DP_ERR(m, head, rc);
    if ((rc = dp_codes(src, D, a1, code, cv, &nc))) return DP_ERR(m, head, rc);
    Sx *res = NULL;
    if (!strcmp(head, "MeasureBehavioral")) {
        DcQ g = D->g; const Sx *dsc = NULL;
        for (size_t i = 2; i < q->n; i++) { if (sx_head_is(q->items[i], "Precision")) continue; if (dsc) { res = dc_invalid(m, "%s: expected at most one (Discount r)", head); goto out; } dsc = q->items[i]; }
        if (dsc && (!sx_head_is(dsc, "Discount") || dsc->n != 2 || st_rat(dsc->items[1], &g) || dc_q_sign(g) < 0 || dc_q_cmp(g, dc_q(1, 1, ovf)) >= 0)) { res = dc_invalid(m, "%s: expected (Discount r) with 0 <= r < 1", head); goto out; }
        if (!dp_values_tol(src, D)) { res = dc_unsupported(m, "%s: the reward queries of %s need (Values T) with T a OneMinusAbsoluteDifference tolerance", head, of); goto out; }
        if (D->ns > DP_BEH_MAXS) { res = dc_unsupported(m, "%s: more than %d states (DP_BEH_MAXS)", head, DP_BEH_MAXS); goto out; }
        static DcQ d[ST_MAXE][ST_MAXE]; static int bind[DP_BEH_MAXS * DP_BEH_MAXS / 2]; int rounds;
        rc = dp_behav(D, g, d, bind, &rounds, ovf);
        if (rc == -1) { res = DP_OVF(m, head); goto out; }
        if (rc == -2) { res = dc_unsupported(m, "%s: no stable strategy within %d rounds (DP_BEH_ROUNDS)", head, DP_BEH_ROUNDS); goto out; }
        int wx = -1, wy = -1; DcQ def = dc_q(0, 1, ovf);
        for (int x = 0; x < D->ns; x++) for (int y = x + 1; y < D->ns; y++) if (code[x] == code[y] && (wx < 0 || dc_q_cmp(d[x][y], def) > 0)) { wx = x; wy = y; def = d[x][y]; }
        Sx *val = dc_form("Value", dc_form("BehavioralDefect", st_rsx(def), NULL), dc_form("Discount", st_rsx(g), NULL), NULL);
        if (wx >= 0) sx_push(val, dc_form("Pair", sx_copy(D->st[wx]), sx_copy(D->st[wy]), NULL));
        Sx *dt = dc_form("Distances", NULL), *bt = dc_form("Binding", NULL); int p = 0;
        for (int x = 0; x < D->ns; x++) for (int y = x + 1; y < D->ns; y++, p++) {
            sx_push(dt, dc_form("Pair", sx_copy(D->st[x]), sx_copy(D->st[y]), st_rsx(d[x][y]), NULL));
            sx_push(bt, dc_form("Pair", sx_copy(D->st[x]), sx_copy(D->st[y]), bind[p] < 0 ? dc_sym("d0") : sx_copy(D->ac[bind[p]]), NULL)); }
        Sx *ev = dc_form("Evidence", dc_form("Certificate", dc_form("Kind", dc_sym("ExactFixedPoint"), NULL), dc_form("Rounds", dc_int(rounds), NULL), dt, bt, NULL), NULL);
        if (*ovf) { sx_free(val); sx_free(ev); res = DP_OVF(m, head); goto out; }
        res = st_env(m, VERDICT_HOLDS, q, "Representation", a1, val, ev, NULL); goto out;
    }
    if (q->n != 2) { res = dc_invalid(m, "%s: takes only the representation", head); goto out; }
    int cur = !strcmp(head, "InduceExact"); Sx *wit = NULL;
    for (int x = 0; x < D->ns && cur && !wit; x++) for (int y = x + 1; y < D->ns && !wit; y++) if (code[x] == code[y])
        for (int a = 0; a < D->na && !wit; a++) if (dc_q_cmp(D->r[x][a], D->r[y][a]))
            wit = dc_form("Witness", dc_form("Current", NULL), dc_form("Pair", sx_copy(D->st[x]), sx_copy(D->st[y]), NULL), dc_form("Query", dc_form("reward", sx_copy(D->ac[a]), NULL), NULL),
                dc_form("Values", st_rsx(D->r[x][a]), st_rsx(D->r[y][a]), NULL), NULL);
    static DcQ px[DP_MAXS], py[DP_MAXS];
    for (int x = 0; x < D->ns && !wit; x++) for (int y = x + 1; y < D->ns && !wit; y++) if (code[x] == code[y])
        for (int a = 0; a < D->na && !wit; a++) {
            for (int c = 0; c < nc; c++) px[c] = py[c] = dc_q(0, 1, ovf);
            for (int z = 0; z < D->ns; z++) { px[code[z]] = dc_q_add(px[code[z]], D->P[x][a][z], ovf); py[code[z]] = dc_q_add(py[code[z]], D->P[y][a][z], ovf); }
            for (int c = 0; c < nc && !wit; c++) if (dc_q_cmp(px[c], py[c]))
                wit = dc_form("Witness", dc_form("Update", NULL), dc_form("Pair", sx_copy(D->st[x]), sx_copy(D->st[y]), NULL), dc_form("Action", sx_copy(D->ac[a]), NULL),
                    dc_form("Code", sx_copy(cv[c]), NULL), dc_form("Masses", st_rsx(px[c]), st_rsx(py[c]), NULL), NULL);
        }
    if (*ovf) { sx_free(wit); res = DP_OVF(m, head); goto out; }
    Sx *ev = dc_form("Evidence", dc_form("Certificate", dc_form("Kind", dc_sym(cur ? "MDPHomomorphismCheck" : "PushedRowsCheck"), NULL), dc_form("Codes", dc_int(nc), NULL), NULL), NULL);
    if (wit) { res = st_env(m, VERDICT_FAILS, q, "Representation", a1, dc_form("Value", wit, NULL), ev, NULL); goto out; }
    Sx *val = dc_form("Value", NULL);
    if (cur) {   /* the quotient process: per code, per action, the reward and the pushed row of the least state with that code */
        Sx *qt = dc_form("Quotient", dc_form("Classes", dc_int(nc), NULL), NULL);
        for (int c = 0; c < nc; c++) { int x = 0; while (code[x] != c) x++;
            Sx *row = sx_list(); sx_push(row, sx_copy(cv[c]));
            Sx *bl = dc_form("Block", NULL); for (int z = 0; z < D->ns; z++) if (code[z] == c) sx_push(bl, sx_copy(D->st[z])); sx_push(row, bl);
            for (int a = 0; a < D->na; a++) {
                for (int k = 0; k < nc; k++) px[k] = dc_q(0, 1, ovf);
                for (int z = 0; z < D->ns; z++) px[code[z]] = dc_q_add(px[code[z]], D->P[x][a][z], ovf);
                Sx *pr = dc_form("Row", NULL); for (int k = 0; k < nc; k++) if (!dc_q_is_zero(px[k])) sx_push(pr, dp_kv(cv[k], st_rsx(px[k])));
                sx_push(row, dc_form("Action", sx_copy(D->ac[a]), dc_form("Reward", st_rsx(D->r[x][a]), NULL), pr, NULL)); }
            sx_push(qt, row); }
        sx_push(val, qt);
    } else sx_push(val, dc_form("UpdatesExact", dc_sym("True"), NULL));
    res = st_env(m, VERDICT_HOLDS, q, "Representation", a1, val, ev, NULL);
out:
    for (int c = 0; c < nc; c++) sx_free(cv[c]);
    return res;
}
/* ---- a hidden component (InformedFlow): the fiber of a code, the hidden weights, freshness ---- */
/* the Product component of the state carrier whose carrier is cn, or -1 */
static int dp_comp(const Sx *src, const DpProc *D, const char *cn) {
    const Sx *cd = st_decl(src, "Carrier", D->scar), *pr = cd ? st_field(cd, "Product") : NULL;
    for (size_t i = 1; pr && cn && i < pr->n; i++) if (sx_is_sym(pr->items[i], cn)) return (int)i;
    return -1;
}
/* fresh: every row is (pushed code mass) x pi(hidden of the successor), the same pi for every state and action, and
 * every fiber holds each hidden value once.  pi read from the weights w (w[x] = pi(hidden x)); returns 1 fresh */
static int dp_fresh(const DpProc *D, const int *code, int nc, const DcQ *w, int *ovf) {
    for (int c = 0; c < nc; c++) { DcQ s = dc_q(0, 1, ovf); for (int y = 0; y < D->ns; y++) if (code[y] == c) s = dc_q_add(s, w[y], ovf); if (dc_q_cmp(s, dc_q(1, 1, ovf))) return 0; }
    for (int x = 0; x < D->ns; x++) for (int a = 0; a < D->na; a++) {
        DcQ pc[DP_MAXS]; for (int c = 0; c < nc; c++) pc[c] = dc_q(0, 1, ovf);
        for (int y = 0; y < D->ns; y++) pc[code[y]] = dc_q_add(pc[code[y]], D->P[x][a][y], ovf);
        for (int y = 0; y < D->ns; y++) if (dc_q_cmp(D->P[x][a][y], dc_q_mul(pc[code[y]], w[y], ovf))) return 0;
    }
    return 1;
}
/* hidden weights from a measure H on the component carrier: w[x] = H(component j of x) */
static int dp_hidden_w(const Sx *src, const DpProc *D, const Sx *u, int *j, DcQ *w, int *ovf) {
    const Sx *d = u && u->n == 2 && u->items[1]->kind == SX_SYM ? st_decl(src, "Measure", u->items[1]->text) : NULL, *ms = d ? st_field(d, "Masses") : NULL, *on = d ? st_field(d, "On") : NULL;
    if (!ms || !on || on->n != 2 || on->items[1]->kind != SX_SYM) return dp_fail(-1, "(Under H) must name a Measure");
    *j = dp_comp(src, D, on->items[1]->text);
    if (*j < 0) return dp_fail(-1, "(Under %s): its carrier %s is not a component of the states %s", u->items[1]->text, on->items[1]->text, D->scar);
    for (int x = 0; x < D->ns; x++) { w[x] = dc_q(0, 1, ovf); const Sx *hv = D->st[x]->items[*j];
        for (size_t k = 1; k < ms->n; k++) { const Sx *e = ms->items[k]; DcQ m;
            if (e->kind != SX_LIST || e->n != 2 || st_rat(e->items[1], &m) || dc_q_sign(m) < 0) return dp_fail(-1, "Measure %s: a mass is not a non-negative rational", u->items[1]->text);
            if (st_veq(e->items[0], hv)) w[x] = dc_q_add(w[x], m, ovf); } }
    return 0;
}
/* the averaged process on the codes (registry AverageModel: "the process on the codes whose rewards and pushed rows are
 * averaged over each fiber under Under; admitted only when the hidden part is fresh ...; InvalidInput otherwise") */
static int dp_average(const Sx *src, const Sx *e, DpProc *A, DpProc *D, int *ovf) {
    const char *pn = st_name(e, 1); const Sx *th = st_opt(e, "Through"), *u = st_opt(e, "Under");
    if (!sx_head_is(e, "AverageModel") || !pn || !th || !u) return dp_fail(-1, "expected (AverageModel P (Through R) (Under H)) on a DecisionProcess");
    int rc = dp_load(src, pn, D, ovf); if (rc) return rc;
    static int code[DP_MAXS]; static DcQ w[DP_MAXS]; int nc = 0, j;
    dp_free(A); if ((rc = dp_codes(src, D, st_name(th, 1), code, A->st, &nc))) return rc;
    A->ns = nc; A->na = D->na; A->g = D->g; A->decl = D->decl; snprintf(A->name, ST_NM, "%s", "AverageModel"); snprintf(A->scar, ST_NM, "%s", "codes");
    for (int a = 0; a < D->na; a++) A->ac[a] = sx_copy(D->ac[a]);
    if ((rc = dp_hidden_w(src, D, u, &j, w, ovf))) return rc;
    if (!dp_fresh(D, code, nc, w, ovf)) return dp_fail(-1, "AverageModel %s (Through %s): the hidden part is not fresh (redrawn from %s at every step, independently of the rest)", pn, st_name(th, 1), st_name(u, 1));
    for (int c = 0; c < nc; c++) for (int a = 0; a < D->na; a++) {
        for (int k = 0; k < nc; k++) A->P[c][a][k] = dc_q(0, 1, ovf);
        A->r[c][a] = dc_q(0, 1, ovf); dc_law_init(&A->RL[c][a]);
        for (int x = 0; x < D->ns; x++) if (code[x] == c && !dc_q_is_zero(w[x])) {
            A->r[c][a] = dc_q_add(A->r[c][a], dc_q_mul(w[x], D->r[x][a], ovf), ovf);
            for (int y = 0; y < D->ns; y++) A->P[c][a][code[y]] = dc_q_add(A->P[c][a][code[y]], dc_q_mul(w[x], D->P[x][a][y], ovf), ovf);
            for (size_t i = 0; i < D->RL[x][a].n; i++) if (dc_law_add(&A->RL[c][a], D->RL[x][a].val[i], dc_q_mul(w[x], D->RL[x][a].m[i], ovf), ovf)) return dp_fail(-2, "out of memory");
        }
    }
    return *ovf ? dp_fail(-2, "exact rational limit (bignum memory cap)") : 0;
}
static int dp_qsort_cmp(const void *a, const void *b) { DcQ x, y; Sx *const *p = a, *const *q = b; st_rat(*p, &x); st_rat(*q, &y); return dc_q_cmp(x, y); }
static Sx *dp_req_average(DcModule *m, const Sx *q, const char *head, int *ovf) {
    const Sx *src = m->source;
    if (strcmp(head, "CheckEqual") || q->n < 3) return NULL;
    const Sx *l = q->items[1], *rr = q->items[2];
    int lav = sx_head_is(l, "AverageModel") && dp_isproc(src, st_name(l, 1)), rav = sx_head_is(rr, "AverageModel") && dp_isproc(src, st_name(rr, 1));
    if (!lav && !rav && !(l->kind == SX_SYM && dp_isproc(src, l->text))) return NULL;
    const Sx *cmp = st_opt(q, "Compare"); int means = 0;
    for (size_t i = 3; i < q->n; i++) if (!sx_head_is(q->items[i], "Compare")) return dc_invalid(m, "%s: takes only (Compare Laws|Means)", head);
    if (cmp && (cmp->n != 2 || !(sx_is_sym(cmp->items[1], "Means") || sx_is_sym(cmp->items[1], "Laws")))) return dc_invalid(m, "%s: (Compare Laws) or (Compare Means)", head);
    means = cmp && sx_is_sym(cmp->items[1], "Means");
    static DpProc L, R, T; int rc;
    if (lav) rc = dp_average(src, l, &L, &T, ovf); else rc = l->kind == SX_SYM ? dp_load(src, l->text, &L, ovf) : dp_fail(-1, "the left side must be a DecisionProcess or an AverageModel of one");
    if (rc) return DP_ERR(m, head, rc);
    if (rav) rc = dp_average(src, rr, &R, &T, ovf); else rc = rr->kind == SX_SYM ? dp_load(src, rr->text, &R, ovf) : dp_fail(-1, "the right side must be a DecisionProcess or an AverageModel of one");
    if (rc) return DP_ERR(m, head, rc);
    int ok = L.ns == R.ns && L.na == R.na;
    for (int x = 0; x < L.ns && ok; x++) ok = sx_equal(L.st[x], R.st[x]) || st_veq(L.st[x], R.st[x]);
    for (int a = 0; a < L.na && ok; a++) ok = sx_equal(L.ac[a], R.ac[a]);
    if (!ok) return dc_invalid(m, "%s: the two decision processes have different states or actions", head);
    Sx *wit = NULL;
    for (int x = 0; x < L.ns && !wit; x++) for (int a = 0; a < L.na && !wit; a++) {
        for (int y = 0; y < L.ns && !wit; y++) if (dc_q_cmp(L.P[x][a][y], R.P[x][a][y]))
            wit = dc_form("Witness", dc_form("State", sx_copy(L.st[x]), NULL), dc_form("Action", sx_copy(L.ac[a]), NULL), dc_form("Successor", sx_copy(L.st[y]), NULL),
                dc_form("Masses", st_rsx(L.P[x][a][y]), st_rsx(R.P[x][a][y]), NULL), NULL);
        if (wit) break;
        if (means) { if (dc_q_cmp(L.r[x][a], R.r[x][a])) wit = dc_form("Witness", dc_form("State", sx_copy(L.st[x]), NULL), dc_form("Action", sx_copy(L.ac[a]), NULL),
                dc_form("Means", st_rsx(L.r[x][a]), st_rsx(R.r[x][a]), NULL), NULL); continue; }
        Sx *vals[512]; int nv = 0; const DcLaw *LL = &L.RL[x][a], *RL = &R.RL[x][a];
        for (size_t i = 0; i < LL->n && nv < 512; i++) vals[nv++] = LL->val[i];
        for (size_t i = 0; i < RL->n && nv < 512; i++) { int dup = 0; for (int k = 0; k < nv && !dup; k++) dup = sx_equal(vals[k], RL->val[i]); if (!dup) vals[nv++] = RL->val[i]; }
        DcQ t; int allrat = 1; for (int k = 0; k < nv; k++) if (st_rat(vals[k], &t)) allrat = 0;
        if (allrat) qsort(vals, (size_t)nv, sizeof *vals, dp_qsort_cmp);
        for (int k = 0; k < nv && !wit; k++) { DcQ ml = dc_q(0, 1, ovf), mr = dc_q(0, 1, ovf);
            for (size_t i = 0; i < LL->n; i++) if (sx_equal(LL->val[i], vals[k])) ml = dc_q_add(ml, LL->m[i], ovf);
            for (size_t i = 0; i < RL->n; i++) if (sx_equal(RL->val[i], vals[k])) mr = dc_q_add(mr, RL->m[i], ovf);
            if (dc_q_cmp(ml, mr)) wit = dc_form("Witness", dc_form("State", sx_copy(L.st[x]), NULL), dc_form("Action", sx_copy(L.ac[a]), NULL),
                dc_form("RewardValue", sx_copy(vals[k]), NULL), dc_form("Masses", st_rsx(ml), st_rsx(mr), NULL), NULL); }
    }
    if (*ovf) { sx_free(wit); return DP_OVF(m, head); }
    Sx *val = dc_form("Value", dc_form("Equal", dc_sym(wit ? "False" : "True"), NULL), dc_form("Compare", dc_sym(means ? "Means" : "Laws"), NULL), NULL);
    if (wit) sx_push(val, wit);
    Sx *ev = dc_form("Evidence", dc_form("Certificate", dc_form("Kind", dc_sym(lav || rav ? "FreshHiddenAverage" : "CellwiseComparison"), NULL), NULL), NULL);
    return st_env(m, wit ? VERDICT_FAILS : VERDICT_HOLDS, q, "DecisionProcess", lav ? st_name(l, 1) : l->kind == SX_SYM ? l->text : "?", val, ev, NULL);
}
/* EvaluatePolicy (With O) (Through R) (Under P) on a decision process with a fresh hidden component read by O's channel:
 * the best policy on (code, reading), net of the per-step cost, values on the hidden states (registry EvaluatePolicy:
 * "the method reads the state component whose carrier is its channel's input once per step before the action, the
 * policy also sees the code of Through, and values are computed on the hidden states, never by substituting the
 * reading for the state").  Policy iteration on the (code, reading) contexts with the posterior weights (ours). */
static Sx *dp_req_with(DcModule *m, const Sx *q, const char *head, DpProc *D, const DcQ *mu, int *ovf) {
    const Sx *src = m->source, *wf = st_opt(q, "With"), *th = st_opt(q, "Through");
    const Sx *om = st_decl(src, "ObservationMethod", st_name(wf, 1)), *chf = om ? st_field(om, "Channel") : NULL, *cf = om ? st_field(om, "Cost") : NULL;
    const Sx *kd = chf ? st_decl(src, "TransitionKernel", st_name(chf, 1)) : NULL, *kfr = kd ? st_field(kd, "From") : NULL, *kto = kd ? st_field(kd, "To") : NULL;
    DcQ cost;
    if (!om || !kd || !kfr || !kto || !cf || cf->n != 2 || st_rat(cf->items[1], &cost) || dc_q_sign(cost) < 0)
        return dc_invalid(m, "%s: (With O) must name an ObservationMethod with (Channel K), K a TransitionKernel, and (Cost c >= 0)", head);
    if (!th) return dc_unsupported(m, "%s: (With O) on a DecisionProcess without (Through R) is outside this step (ours)", head);
    int j = dp_comp(src, D, st_name(kfr, 1));
    if (j < 0) return dc_invalid(m, "%s: the channel input %s is not a component of the states %s", head, st_name(kfr, 1), D->scar);
    static Sx *rd[DP_MAXS]; int nr = dp_elems(src, kto->items[1], rd, DP_MAXS); if (nr < 0) return DP_ERR(m, head, nr);
    static int code[DP_MAXS]; static Sx *cv[DP_MAXS]; int nc = 0, rc; Sx *res = NULL;
    static DcQ K[DP_MAXS][DP_MAXS], w[DP_MAXS], V[DP_MAXS];   /* K[x][r]: reading law at the hidden value of x; w[x]: fresh law of the hidden value */
    if ((rc = dp_codes(src, D, st_name(th, 1), code, cv, &nc))) { res = DP_ERR(m, head, rc); goto out2; }
    for (int x = 0; x < D->ns; x++) { const Sx *hv = D->st[x]->items[j]; const Sx *row = NULL; DcQ s = dc_q(0, 1, ovf);
        for (size_t i = 2; i < kd->n && !row; i++) if (sx_head_is(kd->items[i], "Row") && kd->items[i]->n >= 2 && st_veq(kd->items[i]->items[1], hv)) row = kd->items[i];
        if (!row) { res = dc_invalid(m, "%s: channel %s has no row for a hidden value", head, st_name(chf, 1)); goto out2; }
        for (int r = 0; r < nr; r++) K[x][r] = dc_q(0, 1, ovf);
        for (size_t i = 2; i < row->n; i++) { const Sx *e = row->items[i]; DcQ p; int r = sx_head_is(e, "Mass") && e->n == 3 ? dp_idx(rd, nr, e->items[1]) : -1;
            if (r < 0 || st_rat(e->items[2], &p) || dc_q_sign(p) < 0) { res = dc_invalid(m, "%s: channel %s: a row entry is not (Mass reading p)", head, st_name(chf, 1)); goto out2; }
            K[x][r] = dc_q_add(K[x][r], p, ovf); s = dc_q_add(s, p, ovf); }
        if (dc_q_cmp(s, dc_q(1, 1, ovf))) { res = dc_invalid(m, "%s: channel %s: a row does not sum to 1", head, st_name(chf, 1)); goto out2; } }
    /* the fresh hidden law: read from the first row with positive mass, then checked on every row and on Under */
    { int found = 0;
      for (int x = 0; x < D->ns && !found; x++) for (int a = 0; a < D->na && !found; a++) for (int c = 0; c < nc && !found; c++) {
          DcQ pc = dc_q(0, 1, ovf); for (int y = 0; y < D->ns; y++) if (code[y] == c) pc = dc_q_add(pc, D->P[x][a][y], ovf);
          if (dc_q_is_zero(pc)) continue;
          found = 1;
          for (int y = 0; y < D->ns; y++) if (code[y] == c) {
              DcQ hv = dc_q_div(D->P[x][a][y], pc, ovf);
              for (int z = 0; z < D->ns; z++) if (st_veq(D->st[z]->items[j], D->st[y]->items[j])) w[z] = hv; } }
      if (!found || !dp_fresh(D, code, nc, w, ovf)) { res = dc_unsupported(m, "%s: the component read by %s is not fresh (redrawn independently at every step); outside this step (ours)", head, st_name(chf, 1)); goto out2; }
      for (int c = 0; c < nc; c++) { DcQ mc = dc_q(0, 1, ovf); for (int x = 0; x < D->ns; x++) if (code[x] == c) mc = dc_q_add(mc, mu[x], ovf);
          for (int x = 0; x < D->ns; x++) if (code[x] == c && dc_q_cmp(mu[x], dc_q_mul(mc, w[x], ovf))) { res = dc_unsupported(m, "%s: the start law does not draw the hidden component from its fresh law; outside this step (ours)", head); goto out2; } } }
    static int pol[DP_MAXS][DP_MAXS]; static DcQ A[DP_MAXS][DP_MAXS + 1];
    for (int c = 0; c < nc; c++) for (int r = 0; r < nr; r++) pol[c][r] = 0;
    int n = D->ns, rounds;
    for (rounds = 1; rounds <= 1000; rounds++) {
        for (int x = 0; x < n; x++) { for (int y = 0; y <= n; y++) A[x][y] = dc_q(x == y, 1, ovf);
            A[x][n] = dc_q_sub(dc_q(0, 1, ovf), cost, ovf);
            for (int r = 0; r < nr; r++) { if (dc_q_is_zero(K[x][r])) continue; int a = pol[code[x]][r];
                A[x][n] = dc_q_add(A[x][n], dc_q_mul(K[x][r], D->r[x][a], ovf), ovf);
                for (int y = 0; y < n; y++) if (!dc_q_is_zero(D->P[x][a][y])) A[x][y] = dc_q_sub(A[x][y], dc_q_mul(dc_q_mul(D->g, K[x][r], ovf), D->P[x][a][y], ovf), ovf); } }
        for (int c = 0; c < n; c++) { int pv = -1; for (int r = c; r < n && pv < 0; r++) if (!dc_q_is_zero(A[r][c])) pv = r;
            if (pv < 0) { res = DP_OVF(m, head); goto out2; }
            if (pv != c) for (int k = 0; k <= n; k++) { DcQ t = A[c][k]; A[c][k] = A[pv][k]; A[pv][k] = t; }
            for (int r = 0; r < n; r++) if (r != c && !dc_q_is_zero(A[r][c])) { DcQ f = dc_q_div(A[r][c], A[c][c], ovf); for (int k = c; k <= n; k++) A[r][k] = dc_q_sub(A[r][k], dc_q_mul(f, A[c][k], ovf), ovf); } }
        for (int x = 0; x < n; x++) V[x] = dc_q_div(A[x][n], A[x][x], ovf);
        int ch = 0;
        for (int c = 0; c < nc; c++) for (int r = 0; r < nr; r++) {
            DcQ qa[DP_MAXA], best = dc_q(0, 1, ovf);
            for (int a = 0; a < D->na; a++) { qa[a] = dc_q(0, 1, ovf);
                for (int x = 0; x < n; x++) if (code[x] == c && !dc_q_is_zero(w[x]) && !dc_q_is_zero(K[x][r])) qa[a] = dc_q_add(qa[a], dc_q_mul(dc_q_mul(w[x], K[x][r], ovf), dp_q(D, V, x, a, ovf), ovf), ovf);
                best = a ? dc_q_max(best, qa[a]) : qa[a]; }
            if (dc_q_cmp(qa[pol[c][r]], best)) { int a = 0; while (dc_q_cmp(qa[a], best)) a++; pol[c][r] = a; ch = 1; } }
        if (*ovf) { res = DP_OVF(m, head); goto out2; }
        if (!ch) break;
    }
    if (rounds > 1000) { res = dc_unsupported(m, "%s: policy iteration did not stop within 1000 rounds", head); goto out2; }
    { DcQ net = dp_start(D, mu, V, ovf);
      Sx *pl = dc_form("Policy", NULL);
      for (int c = 0; c < nc; c++) for (int r = 0; r < nr; r++) { Sx *k = dc_form("Tuple", sx_copy(cv[c]), sx_copy(rd[r]), NULL); sx_push(pl, dp_kv(k, sx_copy(D->ac[pol[c][r]]))); sx_free(k); }
      Sx *val = dc_form("Value", dc_form("NetValue", st_rsx(net), NULL), dc_form("CostPerStep", st_rsx(cost), NULL), pl, dp_vtab("Values", D, V), NULL);
      Sx *ev = dc_form("Evidence", dc_form("Certificate", dc_form("Kind", dc_sym("ReadingPolicyIteration"), NULL), dc_form("Rounds", dc_int(rounds), NULL),
          dc_form("Through", sx_copy(th->items[1]), NULL), dc_form("Channel", sx_copy(chf->items[1]), NULL), NULL), NULL);
      if (*ovf) { sx_free(val); sx_free(ev); res = DP_OVF(m, head); goto out2; }
      res = st_env(m, VERDICT_HOLDS, q, "DecisionProcess", D->name, val, ev, NULL); }
out2:
    for (int c = 0; c < nc; c++) sx_free(cv[c]);
    for (int r = 0; r < nr; r++) sx_free(rd[r]);
    return res;
}
