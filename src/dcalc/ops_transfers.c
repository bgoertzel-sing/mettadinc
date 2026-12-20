#include "ops_internal.h"
#include "ops_run.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* M6 (opt-in, beyond release only): transfers between method systems, spec section 10.2.
 * (MethodSystem S (States X) (Methods M) (Response r) (Observe o f)...) and
 * (Transfer T (Source A) (Target B) (StatePullback phi) (MethodPushforward iota)), phi : X_B -> X_A,
 * iota : M_A -> M_B, are read from m->source; Cases/Table maps are applied by structural key match.
 *   CheckTransfer T [(Metric RewardLawTV|ExpectedReward)]: defect = max over b in X_B, a in M_A of the
 *     distance between r_A(phi b, a) and r_B(b, iota a) (point laws: total variation 0/1; expected reward:
 *     |difference|), and every observer o declared on B must satisfy o_A(phi b) = o_B(b).
 *     Checked iff the defect is 0 and every observer is preserved, else Refuted with a witness.
 *   CheckValuePullback T: max_m r_B(b, m) = max_a r_A(phi b, a) for every b (not a transfer certificate).
 *   LibraryGap T: max over b of (max_m r_B(b, m) - max_a r_B(b, iota a)).
 *   ComposeTransfers (Output D Transfer)...: Poly composition of Checked CheckTransfer premises;
 *     phi = phi_1 o ... o phi_k, iota = iota_k o ... o iota_1, defect = sum of premise defects. */
typedef struct { const char *name; const Sx *d; int xs, ms; const char *resp; Sx *const *tab; } TrSys;   /* tab: tabulated Body response, |X|*|M| */
typedef struct { const char *name; TrSys a, b; const char *phi, *iota; } TrT;

static Sx *rsx(DcRat r) { return dc_form("Rat", dc_int((long)r.n), dc_int((long)r.d), NULL); }
static DcRat rq(long n, long d) { DcRat r; r.n = n; r.d = d; return r; }
static const Sx *kid(const Sx *x, const char *h) {
    for (size_t i = 1; x && x->kind == SX_LIST && i < x->n; i++) if (sx_head_is(x->items[i], h)) return x->items[i];
    return NULL;
}
static const char *arg1(const Sx *x, const char *h) { const Sx *k = kid(x, h); return k && k->n == 2 && k->items[1]->kind == SX_SYM ? k->items[1]->text : NULL; }
static const Sx *decl(const DcModule *m, const char *head, const char *name) {
    const Sx *s = m->source;
    for (size_t i = 2; s && name && i < s->n; i++) { const Sx *d = s->items[i]; if (sx_head_is(d, head) && d->n > 1 && sx_is_sym(d->items[1], name)) return d; }
    return NULL;
}
/* value of a Cases/Table map at arg, or NULL */
/* WX-TRANSFER-2: a map value the literal rows do not give (a Cases row with a pattern, such as ex3's
 * ((Tuple $r $c) (Tuple $c (Sub 4 $r))), or a Body map) is evaluated by dc_eval_map_at and memoised for the process
 * (still reachable).  A fragment limit met there is recorded in tr_frag: an InvalidInput this engine would then report
 * (a map "not total") becomes Unsupported with that reason, never a definitive answer. */
static char tr_frag[300];
typedef struct { char *key; Sx *val; } TrMemo;
static TrMemo *tr_memo; static size_t tr_nmemo, tr_cmemo;
static const Sx *tr_eval_memo(const DcModule *m, const char *map, const Sx *arg) {
    char *as = sx_print(arg); size_t kl = strlen(m->digest) + strlen(map) + strlen(as) + 3;
    char *key = malloc(kl); snprintf(key, kl, "%s|%s|%s", m->digest, map, as); free(as);
    for (size_t i = 0; i < tr_nmemo; i++) if (!strcmp(tr_memo[i].key, key)) { free(key); return tr_memo[i].val; }
    Sx *v = NULL; char cw[200]; int rc = dc_eval_map_at(m, map, arg, &v, cw, sizeof cw);
    if (rc == 2 || rc == 3) {
        char *s = sx_print(arg);
        if (!tr_frag[0]) snprintf(tr_frag, sizeof tr_frag, "map %s on %s %s%s%s", map, s, rc == 3 ? "overflows" : "uses an operator or a call outside the transfer table engine fragment", cw[0] ? ": " : "", cw);
        free(s); free(key); sx_free(v); return NULL;   /* not memoised: the reason must be recorded again in a later request */
    }
    if (rc != 1) { sx_free(v); v = NULL; }
    if (tr_nmemo == tr_cmemo) { tr_cmemo = tr_cmemo ? 2 * tr_cmemo : 256; tr_memo = realloc(tr_memo, tr_cmemo * sizeof *tr_memo); }
    tr_memo[tr_nmemo].key = key; tr_memo[tr_nmemo++].val = v;
    return v;
}
static const Sx *tr_apply(const DcModule *m, const char *map, const Sx *arg) {
    const Sx *d = decl(m, "Map", map);
    if (!d || !arg) return NULL;
    if (d->n == 5 && (sx_head_is(d->items[4], "Cases") || sx_head_is(d->items[4], "Table")))
        for (size_t i = 1; i < d->items[4]->n; i++) { const Sx *r = d->items[4]->items[i]; if (r->kind == SX_LIST && r->n == 2 && sx_equal(r->items[0], arg)) return r->items[1]; }
    if (d->n == 5 && (sx_head_is(d->items[4], "Cases") || sx_head_is(d->items[4], "Body"))) return tr_eval_memo(m, map, arg);
    return NULL;
}
#define dc_invalid(m, ...) (tr_frag[0] ? dc_unsupported((m), "%s", tr_frag) : dc_invalid((m), __VA_ARGS__))
static const Sx *tr_resp(const DcModule *m, const TrSys *s, const Sx *x, const Sx *a) {
    if (s->tab) {   /* WX-TRANSFER-2: a Body response, tabulated on States x Methods by tr_sys */
        int i = x ? dc_carrier_index(&m->car[s->xs], x) : -1, j = a ? dc_carrier_index(&m->car[s->ms], a) : -1;
        return i < 0 || j < 0 ? NULL : s->tab[(size_t)i * m->car[s->ms].n + (size_t)j];
    }
    Sx *t = dc_form("Tuple", sx_copy(x), sx_copy(a), NULL); const Sx *v = tr_apply(m, s->resp, t); sx_free(t); return v;
}
static int in_car(const DcModule *m, int c, const Sx *v) { for (size_t i = 0; v && i < m->car[c].n; i++) if (sx_equal(m->car[c].elems[i], v)) return 1; return 0; }
#define TR_FAIL(rc, ...) do { if ((rc) == -1 && tr_frag[0]) { snprintf(why, wn, "%s", tr_frag); return -2; } snprintf(why, wn, __VA_ARGS__); return rc; } while (0)
/* WX-TRANSFER-2: tabulate a Body response r on X x M (finite: both carriers are enumerated by admission).  r must be
 * declared (From (Product X M)) over the system's States and Methods carriers (a type-form or other From is Unsupported;
 * a Product over other carriers, or missing a factor, is InvalidInput), and must give a value at every (x, a).  Tables
 * are cached per module text, map and carriers for the process lifetime (still reachable, never stale: keyed by digest). */
typedef struct { char digest[65], map[DC_MAX_NAME]; int xs, ms; size_t n; Sx **tab; } TrTab;
static TrTab tr_tabs[32]; static size_t tr_ntabs;
static int tr_tab_body(const DcModule *m, TrSys *s, const Sx *rd, char *why, size_t wn) {
    const Sx *fr = kid(rd, "From"), *dom = fr && fr->n == 2 ? fr->items[1] : NULL;
    const char *xn = m->car[s->xs].name, *mn = m->car[s->ms].name;
    for (size_t i = 0; i < tr_ntabs; i++)
        if (!strcmp(tr_tabs[i].digest, m->digest) && !strcmp(tr_tabs[i].map, s->resp) && tr_tabs[i].xs == s->xs && tr_tabs[i].ms == s->ms) { s->tab = tr_tabs[i].tab; return 0; }
    if (dom && dom->kind == SX_SYM) {   /* a declared Product carrier, (Carrier PD (Of T) (Product X M)), names the same domain */
        const Sx *cd = decl(m, "Carrier", dom->text), *pr = cd ? kid(cd, "Product") : NULL;
        if (pr) dom = pr;
    }
    if (!dom || !sx_head_is(dom, "Product")) {
        char *ds = dom ? sx_print(dom) : NULL;
        snprintf(why, wn, "MethodSystem %s: Body response %s is declared on %s; the transfer table engine tabulates Body responses only on (Product %s %s)", s->name, s->resp, ds ? ds : "no From", xn, mn);
        free(ds); return -2;
    }
    if (dom->n != 3 || !sx_is_sym(dom->items[1], xn) || !sx_is_sym(dom->items[2], mn)) {
        char *ds = sx_print(dom);
        snprintf(why, wn, "MethodSystem %s: Response %s is declared on %s, not on (Product %s %s), the system's States and Methods", s->name, s->resp, ds, xn, mn);
        free(ds); return -1;
    }
    size_t nx = m->car[s->xs].n, nm = m->car[s->ms].n;
    if (nx * nm > 65536) TR_FAIL(-2, "MethodSystem %s: Body response %s on %zu states x %zu methods exceeds the transfer table engine's 65536-entry tabulation limit", s->name, s->resp, nx, nm);
    if (tr_ntabs >= sizeof tr_tabs / sizeof tr_tabs[0]) TR_FAIL(-2, "MethodSystem %s: more than 32 Body responses in one run exceed the transfer table engine's tabulation cache", s->name);
    Sx **tab = calloc(nx && nm ? nx * nm : 1, sizeof *tab);
    for (size_t i = 0; i < nx; i++) for (size_t j = 0; j < nm; j++) {
        Sx *arg = dc_form("Tuple", sx_copy(m->car[s->xs].elems[i]), sx_copy(m->car[s->ms].elems[j]), NULL), *v = NULL; char cw[200];
        int rc = dc_eval_body_map(m, s->resp, arg, &v, cw, sizeof cw);
        if (rc != 1) {
            char *as = sx_print(arg); sx_free(arg);
            for (size_t k = 0; k < i * nm + j; k++) sx_free(tab[k]);
            free(tab);
            if (rc == 0) snprintf(why, wn, "MethodSystem %s: Body response %s has no value at %s%s%s", s->name, s->resp, as, cw[0] ? ": " : "", cw);
            else if (rc == 3) snprintf(why, wn, "MethodSystem %s: Body response %s on %s: integer overflow or out-of-range literal", s->name, s->resp, as);
            else if (rc == 4) snprintf(why, wn, "MethodSystem %s: Body response %s on %s: %s", s->name, s->resp, as, cw);
            else snprintf(why, wn, "MethodSystem %s: Body response %s on %s uses an operator or a call outside the transfer table engine fragment%s%s", s->name, s->resp, as, cw[0] ? ": " : "", cw);
            free(as); return rc == 0 || rc == 4 ? -1 : -2;
        }
        sx_free(arg); tab[i * nm + j] = v;
    }
    TrTab *c = &tr_tabs[tr_ntabs++];
    snprintf(c->digest, sizeof c->digest, "%s", m->digest); snprintf(c->map, sizeof c->map, "%s", s->resp);
    c->xs = s->xs; c->ms = s->ms; c->n = nx * nm; c->tab = tab; s->tab = tab;
    return 0;
}
static int tr_sys(const DcModule *m, const char *nm, TrSys *s, char *why, size_t wn) {
    memset(s, 0, sizeof *s); s->d = decl(m, "MethodSystem", nm);
    if (!s->d) TR_FAIL(dc_name_imported(m->source, nm) ? -2 : -1, "%s names no declared MethodSystem%s", nm ? nm : "?", dc_name_imported(m->source, nm) ? " (imported via Only; the import inliner copies only Carrier/Map/Tolerance)" : "");
    s->name = s->d->items[1]->text; s->resp = arg1(s->d, "Response");
    if ((s->xs = dc_find_carrier(m, arg1(s->d, "States") ? arg1(s->d, "States") : "")) < 0 || (s->ms = dc_find_carrier(m, arg1(s->d, "Methods") ? arg1(s->d, "Methods") : "")) < 0 || !s->resp || !decl(m, "Map", s->resp))
    {   /* lowering-unsupported: States/Methods that name a Carrier declared in the source (or a builtin/imported
         * name) which the table engine skipped are a fragment limit (Unsupported); undeclared names stay InvalidInput. */
        const char *xn = arg1(s->d, "States"), *mn = arg1(s->d, "Methods");
        int frag = xn && mn && s->resp && decl(m, "Map", s->resp)
                   && (s->xs >= 0 || dc_name_known_elsewhere(m->source, xn)) && (s->ms >= 0 || dc_name_known_elsewhere(m->source, mn));
        if (frag) { char ub[160];   /* review 1 finding 3: name the form and the module's libraries */
            TR_FAIL(-2, "MethodSystem %s: States %s / Methods %s is a carrier outside the transfer table engine fragment (libraries: %s)", s->name, xn, mn, dc_module_uses(m->source, ub, sizeof ub)); }
        TR_FAIL(-1, "MethodSystem %s: expected (States Carrier) (Methods Carrier) (Response Map) over declared names", s->name);
    }
    {   /* WX-TRANSFER-2 (was WX-MAPCALL's Unsupported): a Body response map is tabulated on States x Methods */
        const Sx *rd = decl(m, "Map", s->resp);
        if (rd && rd->n == 5 && sx_head_is(rd->items[4], "Body")) { int rc = tr_tab_body(m, s, rd, why, wn); if (rc) return rc; }
    }
    for (size_t i = 0; i < m->car[s->xs].n; i++) for (size_t j = 0; j < m->car[s->ms].n; j++)
        if (!tr_resp(m, s, m->car[s->xs].elems[i], m->car[s->ms].elems[j])) TR_FAIL(-1, "MethodSystem %s: Response %s has no value at some (state, method)", s->name, s->resp);
    return 0;
}
static int tr_load(const DcModule *m, const Sx *tn, TrT *t, char *why, size_t wn) {
    memset(t, 0, sizeof *t);
    const Sx *d = tn && tn->kind == SX_SYM ? decl(m, "Transfer", tn->text) : NULL;
    if (!d) TR_FAIL(-1, "expected the name of a declared Transfer");
    t->name = d->items[1]->text; t->phi = arg1(d, "StatePullback"); t->iota = arg1(d, "MethodPushforward");
    int rc;
    if ((rc = tr_sys(m, arg1(d, "Source"), &t->a, why, wn)) || (rc = tr_sys(m, arg1(d, "Target"), &t->b, why, wn))) return rc;
    for (size_t i = 0; i < m->car[t->b.xs].n; i++) if (!in_car(m, t->a.xs, tr_apply(m, t->phi, m->car[t->b.xs].elems[i])))
        TR_FAIL(-1, "Transfer %s: StatePullback %s must map every state of %s to a state of %s", t->name, t->phi ? t->phi : "?", t->b.name, t->a.name);
    for (size_t i = 0; i < m->car[t->a.ms].n; i++) if (!in_car(m, t->b.ms, tr_apply(m, t->iota, m->car[t->a.ms].elems[i])))
        TR_FAIL(-1, "Transfer %s: MethodPushforward %s must map every method of %s to a method of %s", t->name, t->iota ? t->iota : "?", t->a.name, t->b.name);
    return 0;
}
/* 0 = RewardLawTV, 1 = ExpectedReward, -1 invalid shape, -2 unsupported metric, -4 invalid Within bound.
 * WX-TRANSFER D1: (Within d), d one nonnegative rational, sets *hw = 1 and *win = d (spec l.503-506, l.5128; doc03 l.349-356). */
static int tr_metric(const Sx *q, size_t from, int *hw, DcRat *win) {
    *hw = 0; *win = rq(0, 1);
    int met = 0;
    for (size_t i = from; i < q->n; i++) {
        const Sx *o = q->items[i];
        if (sx_head_is(o, "Within")) {
            if (o->n != 2 || *hw || dc_sx_rat(o->items[1], win) || dc_rat_cmp(*win, rq(0, 1)) < 0) return -4;
            *hw = 1; continue;
        }
        if (!sx_head_is(o, "Metric") || o->n != 2 || o->items[1]->kind != SX_SYM) return -1;
        if (!strcmp(o->items[1]->text, "RewardLawTV")) met = 0; else if (!strcmp(o->items[1]->text, "ExpectedReward")) met = 1; else return -2;
    }
    return met;
}
static int tr_dist(int met, const Sx *u, const Sx *v, DcRat *d, int *ovf) {
    DcRat p, q;
    if (met == 0) { *d = rq(!sx_equal(u, v), 1); if (!sx_equal(u, v) && !dc_sx_rat(u, &p) && !dc_sx_rat(v, &q) && !dc_rat_cmp(p, q)) *d = rq(0, 1); return 0; }
    if (dc_sx_rat(u, &p) || dc_sx_rat(v, &q)) return 1;
    *d = dc_rat_abs(dc_rat_sub(p, q, ovf)); return 0;
}
static const char *METN[2] = { "RewardLawTV", "ExpectedReward" };
#define TR_LOAD(op) \
    int rc = tr_load(m, q->n >= 2 ? q->items[1] : NULL, &t, why, sizeof why); \
    if (rc == -2) return dc_unsupported(m, "%s: %s", op, why); \
    if (rc) return dc_invalid(m, "%s: %s", op, why);
static Sx *tr_subj(const TrT *t) { return dc_form("Subject", dc_form("Transfer", dc_sym(t->name), NULL), dc_form("Source", dc_sym(t->a.name), NULL), dc_form("Target", dc_sym(t->b.name), NULL), NULL); }

static Sx *tr_check(DcRun *r, const Sx *q) {
    DcModule *m = r->m; TrT t; char why[300]; int ovf = 0;
    if (q->n < 2) return dc_invalid(m, "CheckTransfer: expected (CheckTransfer T (Metric M)?)");
    int hw = 0; DcRat win; int met = tr_metric(q, 2, &hw, &win);
    if (met == -1) return dc_invalid(m, "CheckTransfer: options must be (Metric Name)");
    if (met == -2) return dc_unsupported(m, "CheckTransfer: only the RewardLawTV and ExpectedReward metrics are evaluated");
    if (met == -4) return dc_invalid(m, "CheckTransfer: (Within d) needs one nonnegative rational bound d");
    TR_LOAD("CheckTransfer")
    const DcCarrier *XB = &m->car[t.b.xs], *MA = &m->car[t.a.ms];
    /* observers declared on the target must be preserved */
    for (size_t k = 2; k < t.b.d->n; k++) {
        const Sx *o = t.b.d->items[k], *oa = NULL;
        if (!sx_head_is(o, "Observe")) continue;
        if (o->n != 3 || o->items[1]->kind != SX_SYM || o->items[2]->kind != SX_SYM) return dc_invalid(m, "CheckTransfer: MethodSystem %s: expected (Observe name Map)", t.b.name);
        for (size_t j = 2; j < t.a.d->n && !oa; j++) if (sx_head_is(t.a.d->items[j], "Observe") && t.a.d->items[j]->n == 3 && sx_equal(t.a.d->items[j]->items[1], o->items[1])) oa = t.a.d->items[j];
        if (!oa) return dc_invalid(m, "CheckTransfer: observer %s of %s is not declared on %s", o->items[1]->text, t.b.name, t.a.name);
        for (size_t i = 0; i < XB->n; i++) {
            const Sx *b = XB->elems[i], *pb = tr_apply(m, t.phi, b), *vb = tr_apply(m, o->items[2]->text, b), *va = tr_apply(m, oa->items[2]->text, pb);
            if (!va || !vb) return dc_invalid(m, "CheckTransfer: observer %s has no value at some state", o->items[1]->text);
            if (!sx_equal(va, vb)) {
                Sx *ev = dc_form("Evidence", dc_form("Witness", dc_form("Observer", sx_copy(o->items[1]), NULL), dc_form("State", sx_copy(b), NULL),
                                 dc_form("Pulled", sx_copy(pb), NULL), dc_form("Source", sx_copy(va), NULL), dc_form("Target", sx_copy(vb), NULL), NULL), NULL);
                return dc_envelope(m, VERDICT_FAILS, 1, dc_claim_of(q, "Literal"), tr_subj(&t), NULL, ev, NULL);
            }
        }
    }
    DcRat worst = rq(0, 1); size_t wi = 0, wj = 0;
    for (size_t i = 0; i < XB->n; i++) for (size_t j = 0; j < MA->n; j++) {
        const Sx *b = XB->elems[i], *a = MA->elems[j], *pb = tr_apply(m, t.phi, b), *ia = tr_apply(m, t.iota, a); DcRat d;
        if (tr_dist(met, tr_resp(m, &t.a, pb, a), tr_resp(m, &t.b, b, ia), &d, &ovf)) return dc_unsupported(m, "CheckTransfer %s: ExpectedReward needs rational responses", t.name);
        if (dc_rat_cmp(d, worst) > 0) { worst = d; wi = i; wj = j; }
    }
    if (ovf) return dc_unsupported(m, "CheckTransfer %s: rational overflow", t.name);
    Sx *val = dc_form("Value", dc_form("Defect", rsx(worst), NULL), dc_form("Metric", dc_sym(METN[met]), NULL), NULL);
    if (hw) sx_push(val, dc_form("Within", rsx(win), NULL));   /* WX-TRANSFER D1: exact defect, Checked iff defect <= d */
    if (hw ? dc_rat_cmp(worst, win) <= 0 : !worst.n)
        return dc_envelope(m, VERDICT_HOLDS, 1, dc_claim_of(q, "Literal"), tr_subj(&t), val,
                           dc_form("Evidence", dc_form("Pairs", dc_int((long)(XB->n * MA->n)), NULL), NULL), NULL);
    const Sx *b = XB->elems[wi], *a = MA->elems[wj], *pb = tr_apply(m, t.phi, b), *ia = tr_apply(m, t.iota, a);
    Sx *ev = dc_form("Evidence", dc_form("Witness", dc_form("State", sx_copy(b), NULL), dc_form("Method", sx_copy(a), NULL),
                     dc_form("Source", sx_copy(tr_resp(m, &t.a, pb, a)), NULL), dc_form("Target", sx_copy(tr_resp(m, &t.b, b, ia)), NULL),
                     dc_form("Defect", rsx(worst), NULL), NULL), NULL);
    sx_free(val);
    return dc_envelope(m, VERDICT_FAILS, 1, dc_claim_of(q, "Literal"), tr_subj(&t), NULL, ev, NULL);
}
/* max over methods of a rational response; rc 1 if not rational */
static int tr_max(const DcModule *m, const TrSys *s, const Sx *x, const TrT *via, DcRat *out) {
    const DcCarrier *M = &m->car[via ? via->a.ms : s->ms]; int first = 1;
    for (size_t j = 0; j < M->n; j++) {
        const Sx *a = via ? tr_apply(m, via->iota, M->elems[j]) : M->elems[j]; DcRat v;
        if (dc_sx_rat(tr_resp(m, s, x, a), &v)) return 1;
        if (first || dc_rat_cmp(v, *out) > 0) *out = v;
        first = 0;
    }
    return 0;
}
static Sx *tr_vpb(DcRun *r, const Sx *q) {
    DcModule *m = r->m; TrT t; char why[300];
    if (q->n != 2) return dc_invalid(m, "CheckValuePullback: expected (CheckValuePullback T)");
    TR_LOAD("CheckValuePullback")
    const DcCarrier *XB = &m->car[t.b.xs];
    for (size_t i = 0; i < XB->n; i++) {
        const Sx *b = XB->elems[i]; DcRat vb, va;
        if (tr_max(m, &t.b, b, NULL, &vb) || tr_max(m, &t.a, tr_apply(m, t.phi, b), NULL, &va)) return dc_unsupported(m, "CheckValuePullback %s: needs rational responses", t.name);
        if (dc_rat_cmp(va, vb))
            return dc_envelope(m, VERDICT_FAILS, 1, dc_claim_of(q, "Literal"), tr_subj(&t), NULL,
                               dc_form("Evidence", dc_form("Witness", dc_form("State", sx_copy(b), NULL), dc_form("SourceValue", rsx(va), NULL), dc_form("TargetValue", rsx(vb), NULL), NULL), NULL), NULL);
    }
    return dc_envelope(m, VERDICT_HOLDS, 1, dc_claim_of(q, "Literal"), tr_subj(&t), NULL,
                       dc_form("Evidence", dc_form("OptimalValues", dc_form("States", dc_int((long)XB->n), NULL), NULL), dc_form("Note", dc_sym("NotATransferCertificate"), NULL), NULL), NULL);
}
static Sx *tr_gap(DcRun *r, const Sx *q) {
    DcModule *m = r->m; TrT t; char why[300]; int ovf = 0;
    if (q->n != 2) return dc_invalid(m, "LibraryGap: expected (LibraryGap T)");
    TR_LOAD("LibraryGap")
    const DcCarrier *XB = &m->car[t.b.xs]; DcRat gap = rq(0, 1); size_t wi = 0;
    for (size_t i = 0; i < XB->n; i++) {
        DcRat all, lib;
        if (tr_max(m, &t.b, XB->elems[i], NULL, &all) || tr_max(m, &t.b, XB->elems[i], &t, &lib)) return dc_unsupported(m, "LibraryGap %s: needs rational responses", t.name);
        DcRat g = dc_rat_sub(all, lib, &ovf);
        if (i == 0 || dc_rat_cmp(g, gap) > 0) { gap = g; wi = i; }
    }
    if (ovf) return dc_unsupported(m, "LibraryGap %s: rational overflow", t.name);
    return dc_envelope(m, VERDICT_HOLDS, 1, dc_claim_of(q, "Literal"), tr_subj(&t), dc_form("Value", rsx(gap), NULL),
                       dc_form("Evidence", dc_form("WorstState", sx_copy(XB->elems[wi]), NULL), NULL), NULL);
}
static Sx *tr_compose(DcRun *r, const Sx *q) {
    DcModule *m = r->m; char why[300]; TrT t[8]; int k = 0, met = -1, met0 = -1, ovf = 0; DcRat sum = rq(0, 1);
    if (q->n < 3 || q->n > 9) return dc_invalid(m, "ComposeTransfers: expected 2 to 8 (Output Derive Transfer) premises");
    for (size_t i = 1; i < q->n; i++, k++) {
        const Sx *x = q->items[i];
        if (!sx_head_is(x, "Output") || x->n != 3 || x->items[1]->kind != SX_SYM || !sx_is_sym(x->items[2], "Transfer")) return dc_invalid(m, "ComposeTransfers: premise %zu is not (Output Derive Transfer)", i);
        int d = dc_find_derive(m, x->items[1]->text);
        if (d < 0) return dc_name_imported(m->source, x->items[1]->text)
            ? dc_unsupported(m, "ComposeTransfers: %s is an imported Derive; the import inliner copies only Carrier/Map/Tolerance (libraries Transfers, Contracts)", x->items[1]->text)
            : dc_invalid(m, "ComposeTransfers: %s names no declared Derive", x->items[1]->text);
        const Sx *res = dc_run_derive(r, d);
        if (!res) return dc_invalid(m, "ComposeTransfers: Derive %s: cyclic reference", x->items[1]->text);
        DcStatus st = dc_result_status(res);
        if (st == DC_UNSUPPORTED) return dc_unsupported(m, "ComposeTransfers: premise Derive %s is Unsupported", x->items[1]->text);
        const Sx *cl = kid(res, "Claim"), *rqq = cl && cl->n >= 2 ? cl->items[1] : NULL;
        if (!rqq || !sx_head_is(rqq, "CheckTransfer")) return dc_invalid(m, "ComposeTransfers: premise %s is not a CheckTransfer", x->items[1]->text);
        if (st != DC_CHECKED) return dc_invalid(m, "ComposeTransfers: premise %s is %s, not Checked (a value-pullback or refuted transfer is not accepted)", x->items[1]->text, dc_status_name(st));
        int phw; DcRat pwin; int pm = tr_metric(rqq, 2, &phw, &pwin); DcRat dv;   /* WX-TRANSFER D2: a Checked Within premise is accepted */
        const Sx *df = kid(kid(res, "Value"), "Defect");
        if (!df || df->n != 2 || dc_sx_rat(df->items[1], &dv)) return dc_invalid(m, "ComposeTransfers: premise %s carries no (Value (Defect d))", x->items[1]->text);
        if (met0 < 0) met0 = pm;   /* WX-TRANSFER D3 (doc03 l.2106-2108): an exact premise has defect 0 under every metric */
        if (!dc_rat_is_zero(dv)) { if (met >= 0 && pm != met) return dc_unsupported(m, "ComposeTransfers: premises use different metrics"); met = pm; }
        sum = dc_rat_add(sum, dv, &ovf);
        int rc = tr_load(m, rqq->items[1], &t[k], why, sizeof why);
        if (rc == -2) return dc_unsupported(m, "ComposeTransfers: %s", why);   /* lowering-unsupported */
        if (rc) return dc_invalid(m, "ComposeTransfers: %s", why);
        if (k && strcmp(t[k - 1].b.name, t[k].a.name)) return dc_invalid(m, "ComposeTransfers: %s ends at %s but %s starts at %s", t[k - 1].name, t[k - 1].b.name, t[k].name, t[k].a.name);
    }
    if (ovf) return dc_unsupported(m, "ComposeTransfers: rational overflow");
    const DcCarrier *XC = &m->car[t[k - 1].b.xs], *MA = &m->car[t[0].a.ms];
    Sx *pe = dc_form("Entries", NULL), *ie = dc_form("Entries", NULL), *path = dc_form("Path", NULL);
    int idx = 1, idm = 1;
    for (size_t i = 0; i < XC->n; i++) {
        const Sx *x = XC->elems[i];
        for (int s = k - 1; s >= 0; s--) x = tr_apply(m, t[s].phi, x);
        sx_push(pe, dc_form("Map", sx_copy(XC->elems[i]), sx_copy(x), NULL)); if (!sx_equal(x, XC->elems[i])) idx = 0;
    }
    for (size_t i = 0; i < MA->n; i++) {
        const Sx *a = MA->elems[i];
        for (int s = 0; s < k; s++) a = tr_apply(m, t[s].iota, a);
        sx_push(ie, dc_form("Map", sx_copy(MA->elems[i]), sx_copy(a), NULL)); if (!sx_equal(a, MA->elems[i])) idm = 0;
    }
    for (int s = 0; s < k; s++) sx_push(path, dc_sym(t[s].name));
    Sx *val = dc_form("Value", dc_form("Transfer", dc_form("Source", dc_sym(t[0].a.name), NULL), dc_form("Target", dc_sym(t[k - 1].b.name), NULL),
                      dc_form("StatePullback", pe, dc_form("Identity", dc_sym(idx ? "True" : "False"), NULL), NULL),
                      dc_form("MethodPushforward", ie, dc_form("Identity", dc_sym(idm ? "True" : "False"), NULL), NULL),
                      dc_form("Defect", rsx(sum), NULL), dc_form("Metric", dc_sym(METN[met >= 0 ? met : met0 >= 0 ? met0 : 0]), NULL), NULL), NULL);
    Sx *subj = dc_form("Subject", dc_form("Composite", NULL), NULL);
    for (int s = 0; s < k; s++) sx_push(subj->items[1], dc_sym(t[s].name));
    return dc_envelope(m, VERDICT_HOLDS, 1, dc_claim_of(q, "Literal"), subj, val, dc_form("Evidence", dc_form("Composition", dc_form("Rule", dc_sym("PolyComposition"), NULL), path, NULL), NULL), NULL);
}
/* ---- CheckTransferHive (spec 10.4): (TransferHive H (Member S)... (Edge T)... (Cycle S1 ... Sk)... (Gauge S Symmetry)...).
 * Checked iff every edge transfer is exact (RewardLawTV defect 0), every declared Symmetry is a bijective symmetry of
 * its member's response, the gauge groups (closure of the declared symmetries) are intertwined by every edge, and the
 * holonomy around every declared cycle (composite pullback and pushforward at the first member) lies in that
 * member's gauge group.  Without a declared gauge the group is trivial, so a non-identity holonomy is a witness. */
#define TH_MAXM 8
#define TH_MAXE 16
#define TH_MAXG 32
#define TH_MAXV 64
typedef struct { int s[TH_MAXV], a[TH_MAXV]; } Perm;
typedef struct { TrSys sys; int ns, na, ng; Perm g[TH_MAXG]; } ThMem;
typedef struct { TrT t; int src, tgt, phi[TH_MAXV], iota[TH_MAXV]; } ThEdge;
static ThMem th_m[TH_MAXM]; static ThEdge th_e[TH_MAXE]; static Perm th_gen[TH_MAXM][TH_MAXG];
static int th_idx(const DcModule *m, int c, const Sx *v) { for (size_t i = 0; v && i < m->car[c].n; i++) if (sx_equal(m->car[c].elems[i], v)) return (int)i; return -1; }
static int th_tab(const DcModule *m, const char *map, int c1, int c2, int *out) {
    for (size_t i = 0; i < m->car[c1].n; i++) if ((out[i] = th_idx(m, c2, tr_apply(m, map, m->car[c1].elems[i]))) < 0) return -1;
    return 0;
}
static int th_eq(const Perm *p, const Perm *q, int ns, int na) { return !memcmp(p->s, q->s, (size_t)ns * sizeof(int)) && !memcmp(p->a, q->a, (size_t)na * sizeof(int)); }
static int th_find(const ThMem *M, const Perm *p) { for (int i = 0; i < M->ng; i++) if (th_eq(&M->g[i], p, M->ns, M->na)) return i; return -1; }
static int th_syms(const Sx *x) { for (size_t k = 1; k < x->n; k++) if (x->items[k]->kind != SX_SYM) return 0; return 1; }
static int th_mi(int nm, const char *n) { for (int i = 0; n && i < nm; i++) if (!strcmp(th_m[i].sys.name, n)) return i; return -1; }
static Sx *th_ent(const DcModule *m, int c, const int *f) {
    Sx *e = dc_form("Entries", NULL);
    for (size_t i = 0; i < m->car[c].n; i++) sx_push(e, dc_form("Map", sx_copy(m->car[c].elems[i]), sx_copy(m->car[c].elems[f[i]]), NULL));
    return e;
}
static int th_inter(const ThEdge *E, const ThMem *A, const ThMem *B, const Perm *ga, const Perm *gb) {
    (void)B; /* Def 10.2: intertwining is on method parts only (iota^-1 G^M_j iota = G^M_i); state parts need not commute with phi */
    for (int a = 0; a < A->na; a++) if (E->iota[ga->a[a]] != gb->a[E->iota[a]]) return 0;
    return 1;
}
static Sx *th_subj(const char *hn) { return dc_form("Subject", dc_form("TransferHive", dc_sym(hn), NULL), NULL); }
static Sx *th_fail(DcModule *m, const Sx *q, const char *hn, Sx *wit) {
    return dc_envelope(m, VERDICT_FAILS, 1, dc_claim_of(q, "Literal"), th_subj(hn), NULL, dc_form("Evidence", wit, NULL), NULL);
}
/* wx-ex3-graded: (GaugeFrom Member Symmetry ...) on a TransferHive (doc03 l.1931-1936, l.2131-2132, registry entry l.4476-4480):
 * the gauge declared at one member is carried along the declared edges by conjugation, methods iota o g o iota^-1
 * (doc03 l.1762-1763, oracle transport()) and states phi^-1 o g o phi (ours: the state part of the same conjugation;
 * phi and iota must be bijections, otherwise Unsupported), and the transport around each declared Cycle must return the
 * declared group.  On entry th_m[base] holds the closed declared group and every other member the identity group.
 * Returns 0 (gauges filled), 1 (*wit = transport witness), -1 invalid, -2 unsupported. */
static int th_conj(const ThEdge *E, const ThMem *A, const ThMem *B, const int *phinv, const int *ionv, int fwd, const Perm *p, Perm *q) {
    if (fwd) { for (int a = 0; a < A->na; a++) q->a[E->iota[a]] = E->iota[p->a[a]]; for (int y = 0; y < B->ns; y++) q->s[y] = phinv[p->s[E->phi[y]]]; }
    else     { for (int a = 0; a < A->na; a++) q->a[a] = ionv[p->a[E->iota[a]]];     for (int x = 0; x < A->ns; x++) q->s[x] = E->phi[p->s[phinv[x]]]; }
    return 0;
}
static int th_gfrom(const DcModule *m, const Sx *d, int nm, int base, const char *hn, Sx **wit, char *why, size_t wn) {
    static ThEdge E[TH_MAXE]; static int phinv[TH_MAXE][TH_MAXV], ionv[TH_MAXE][TH_MAXV]; static Perm tmp[TH_MAXG]; int ne = 0, reached[TH_MAXM] = {0};
    for (size_t i = 2; i < d->n; i++) if (sx_head_is(d->items[i], "Edge")) {
        const Sx *x = d->items[i]; ThEdge *e = &E[ne];
        if (x->n != 2) TR_FAIL(-1, "TransferHive %s: expected (Edge Transfer)", hn);
        if (ne >= TH_MAXE) TR_FAIL(-2, "TransferHive %s: more than %d edges", hn, TH_MAXE);
        int rc = tr_load(m, x->items[1], &e->t, why, wn); if (rc) return rc;
        if ((e->src = th_mi(nm, e->t.a.name)) < 0 || (e->tgt = th_mi(nm, e->t.b.name)) < 0) TR_FAIL(-1, "TransferHive %s: Edge %s joins a non-member", hn, e->t.name);
        if (th_tab(m, e->t.phi, e->t.b.xs, e->t.a.xs, e->phi) || th_tab(m, e->t.iota, e->t.a.ms, e->t.b.ms, e->iota)) TR_FAIL(-1, "TransferHive %s: Edge %s maps are not total", hn, e->t.name);
        const ThMem *A = &th_m[e->src], *B = &th_m[e->tgt]; int hs[TH_MAXV] = {0}, ha[TH_MAXV] = {0}, bij = A->ns == B->ns && A->na == B->na;
        for (int y = 0; bij && y < B->ns; y++) { if (hs[e->phi[y]]++) bij = 0; phinv[ne][e->phi[y]] = y; }
        for (int a = 0; bij && a < A->na; a++) { if (ha[e->iota[a]]++) bij = 0; ionv[ne][e->iota[a]] = a; }
        if (!bij) TR_FAIL(-2, "TransferHive %s: GaugeFrom transports a gauge by conjugation, which needs a bijective pullback and pushforward; Edge %s is not bijective", hn, e->t.name);
        ne++;
    }
    reached[base] = 1;
    for (int changed = 1; changed; ) {
        changed = 0;
        for (int e = 0; e < ne; e++) {
            int fwd = reached[E[e].src] && !reached[E[e].tgt], bwd = !reached[E[e].src] && reached[E[e].tgt];
            if (!fwd && !bwd) continue;
            ThMem *A = &th_m[E[e].src], *B = &th_m[E[e].tgt], *F = fwd ? A : B, *T = fwd ? B : A;
            for (int g = 0; g < F->ng; g++) th_conj(&E[e], A, B, phinv[e], ionv[e], fwd, &F->g[g], &T->g[g]);
            T->ng = F->ng; reached[fwd ? E[e].tgt : E[e].src] = 1; changed = 1;
        }
    }
    for (int i = 0; i < nm; i++) if (!reached[i]) TR_FAIL(-2, "TransferHive %s: GaugeFrom: member %s is not reached from %s along the declared edges", hn, th_m[i].sys.name, th_m[base].sys.name);
    for (size_t i = 2; i < d->n; i++) if (sx_head_is(d->items[i], "Cycle")) {
        const Sx *x = d->items[i]; int k = (int)x->n - 1, cyc[TH_MAXM * 4] = {0}, ng;
        if (k < 2 || k > TH_MAXM * 4) TR_FAIL(-1, "TransferHive %s: a Cycle needs 2 or more members", hn);
        for (int j = 0; j < k; j++) if (x->items[j + 1]->kind != SX_SYM || (cyc[j] = th_mi(nm, x->items[j + 1]->text)) < 0) TR_FAIL(-1, "TransferHive %s: Cycle entry %d is not a member", hn, j + 1);
        const ThMem *U = &th_m[cyc[0]]; ng = U->ng;
        for (int g = 0; g < ng; g++) tmp[g] = U->g[g];
        for (int j = 0; j < k; j++) {
            int e = -1; for (int f = 0; f < ne && e < 0; f++) if (E[f].src == cyc[j] && E[f].tgt == cyc[(j + 1) % k]) e = f;
            if (e < 0) TR_FAIL(-1, "TransferHive %s: no Edge from %s to %s on the Cycle", hn, th_m[cyc[j]].sys.name, th_m[cyc[(j + 1) % k]].sys.name);
            for (int g = 0; g < ng; g++) { Perm q; th_conj(&E[e], &th_m[E[e].src], &th_m[E[e].tgt], phinv[e], ionv[e], 1, &tmp[g], &q); tmp[g] = q; }
        }
        int same = 1;
        for (int g = 0; g < ng && same; g++) if (th_find(U, &tmp[g]) < 0) same = 0;
        if (!same) {
            Sx *ret = dc_form("Returned", NULL);
            for (int g = 0; g < ng; g++) sx_push(ret, dc_form("Element", dc_form("States", th_ent(m, U->sys.xs, tmp[g].s), NULL), dc_form("Methods", th_ent(m, U->sys.ms, tmp[g].a), NULL), NULL));
            Sx *dec = dc_form("Declared", NULL);
            for (int g = 0; g < ng; g++) sx_push(dec, dc_form("Element", dc_form("States", th_ent(m, U->sys.xs, U->g[g].s), NULL), dc_form("Methods", th_ent(m, U->sys.ms, U->g[g].a), NULL), NULL));
            *wit = dc_form("Witness", dc_form("GaugeTransport", sx_copy(x), NULL), dc_form("Member", dc_sym(U->sys.name), NULL), dec, ret, NULL);
            return 1;
        }
    }
    return 0;
}
/* the transported gauges as reported in the certificate: (TransportedGauges (Member (Methods (Entries ..)) ...) ...) */
static Sx *th_gauges(const DcModule *m, int nm) {
    Sx *r = dc_form("TransportedGauges", NULL);
    for (int i = 0; i < nm; i++) {
        Sx *g = dc_form(th_m[i].sys.name, NULL);
        for (int k = 0; k < th_m[i].ng; k++) sx_push(g, dc_form("Methods", th_ent(m, th_m[i].sys.ms, th_m[i].g[k].a), NULL));
        sx_push(r, g);
    }
    return r;
}
static Sx *tr_hive(DcRun *r, const Sx *q) {
    DcModule *m = r->m; char why[300]; int nm = 0, ne = 0, ovf = 0, ngen[TH_MAXM] = {0};
    if (q->n != 2 || q->items[1]->kind != SX_SYM) return dc_invalid(m, "CheckTransferHive: expected (CheckTransferHive Name)");
    const Sx *d = decl(m, "TransferHive", q->items[1]->text);
    if (!d) return dc_invalid(m, "CheckTransferHive: %s names no declared TransferHive", q->items[1]->text);
    const char *hn = d->items[1]->text;
    int gfrom = -1; const Sx *gfd = kid(d, "GaugeFrom");   /* wx-ex3-graded: GaugeFrom, beyond only (the Hives library has no release) */
    if (gfd && kid(d, "Gauge")) return dc_invalid(m, "CheckTransferHive %s: declare either (Gauge ...) fields or one (GaugeFrom ...), not both", hn);
    { int ngf = 0; for (size_t i = 2; i < d->n; i++) if (sx_head_is(d->items[i], "GaugeFrom")) ngf++;
      if (ngf > 1) return dc_invalid(m, "CheckTransferHive %s: more than one (GaugeFrom ...)", hn); }
    for (size_t i = 2; i < d->n; i++) if (sx_head_is(d->items[i], "Member")) {
        const Sx *x = d->items[i];
        if (x->n != 2 || x->items[1]->kind != SX_SYM) return dc_invalid(m, "CheckTransferHive %s: expected (Member MethodSystem)", hn);
        if (nm >= TH_MAXM) return dc_unsupported(m, "CheckTransferHive %s: more than %d members", hn, TH_MAXM);
        ThMem *M = &th_m[nm];
        { int trc = tr_sys(m, x->items[1]->text, &M->sys, why, sizeof why);
          if (trc == -2) return dc_unsupported(m, "CheckTransferHive %s: %s", hn, why);
          if (trc) return dc_invalid(m, "CheckTransferHive %s: %s", hn, why); }
        if (th_mi(nm, M->sys.name) >= 0) return dc_invalid(m, "CheckTransferHive %s: Member %s declared twice", hn, M->sys.name);
        M->ns = (int)m->car[M->sys.xs].n; M->na = (int)m->car[M->sys.ms].n;
        if (M->ns > TH_MAXV || M->na > TH_MAXV) return dc_unsupported(m, "CheckTransferHive %s: carriers above %d values", hn, TH_MAXV);
        M->ng = 1; for (int s = 0; s < M->ns; s++) M->g[0].s[s] = s; for (int a = 0; a < M->na; a++) M->g[0].a[a] = a;
        nm++;
    }
    if (nm < 2) return dc_invalid(m, "CheckTransferHive %s: needs at least two Members", hn);
    for (size_t i = 2; i < d->n; i++) if (sx_head_is(d->items[i], "Gauge") || sx_head_is(d->items[i], "GaugeFrom")) {
        const Sx *x = d->items[i]; int mi;
        if (x->n < 3 || !th_syms(x) || (mi = th_mi(nm, x->items[1]->text)) < 0)
            return dc_invalid(m, "CheckTransferHive %s: expected (%s Member Symmetry ...) on a declared member", hn, x->items[0]->text);
        if (sx_head_is(x, "GaugeFrom")) gfrom = mi;
        ThMem *M = &th_m[mi];
        for (size_t g = 2; g < x->n; g++) {   /* WX-TRANSFER-2: (Gauge Member Symmetry ...), doc03 FullGauge: each symmetry generates the gauge group */
        const char *syn = x->items[g]->text; const Sx *sy = decl(m, "Symmetry", syn);
        if (!sy || !arg1(sy, "Of") || strcmp(arg1(sy, "Of"), M->sys.name)) return dc_invalid(m, "CheckTransferHive %s: Symmetry %s is not declared Of %s", hn, syn, M->sys.name);
        if (ngen[mi] >= TH_MAXG) return dc_unsupported(m, "CheckTransferHive %s: too many gauge generators", hn);
        Perm *p = &th_gen[mi][ngen[mi]]; int seen[TH_MAXV];
        if (th_tab(m, arg1(sy, "States"), M->sys.xs, M->sys.xs, p->s) || th_tab(m, arg1(sy, "Methods"), M->sys.ms, M->sys.ms, p->a))
            return dc_invalid(m, "CheckTransferHive %s: Symmetry %s: (States map) and (Methods map) must be total on the carriers of %s", hn, syn, M->sys.name);
        memset(seen, 0, sizeof seen); for (int s = 0; s < M->ns; s++) seen[p->s[s]]++;
        for (int s = 0; s < M->ns; s++) if (seen[s] != 1) return dc_invalid(m, "CheckTransferHive %s: Symmetry %s: States map is not a bijection", hn, syn);
        memset(seen, 0, sizeof seen); for (int a = 0; a < M->na; a++) seen[p->a[a]]++;
        for (int a = 0; a < M->na; a++) if (seen[a] != 1) return dc_invalid(m, "CheckTransferHive %s: Symmetry %s: Methods map is not a bijection", hn, syn);
        const DcCarrier *X = &m->car[M->sys.xs], *A = &m->car[M->sys.ms];
        for (int s = 0; s < M->ns; s++) for (int a = 0; a < M->na; a++)
            if (!sx_equal(tr_resp(m, &M->sys, X->elems[p->s[s]], A->elems[p->a[a]]), tr_resp(m, &M->sys, X->elems[s], A->elems[a])))
                return th_fail(m, q, hn, dc_form("Witness", dc_form("NotASymmetry", dc_sym(syn), NULL), dc_form("State", sx_copy(X->elems[s]), NULL), dc_form("Method", sx_copy(A->elems[a]), NULL), NULL));
        ngen[mi]++; }
    }
    for (int i = 0; i < nm; i++) {   /* gauge group = closure of the generators */
        ThMem *M = &th_m[i];
        for (int g = 0; g < M->ng; g++) for (int j = 0; j < ngen[i]; j++) {
            Perm p; const Perm *G = &th_gen[i][j];
            for (int s = 0; s < M->ns; s++) p.s[s] = G->s[M->g[g].s[s]];
            for (int a = 0; a < M->na; a++) p.a[a] = G->a[M->g[g].a[a]];
            if (th_find(M, &p) < 0) { if (M->ng >= TH_MAXG) return dc_unsupported(m, "CheckTransferHive %s: gauge group of %s above %d elements", hn, M->sys.name, TH_MAXG); M->g[M->ng++] = p; }
        }
    }
    for (size_t i = 2; i < d->n; i++) if (sx_head_is(d->items[i], "Edge")) {
        const Sx *x = d->items[i];
        if (x->n != 2) return dc_invalid(m, "CheckTransferHive %s: expected (Edge Transfer)", hn);
        if (ne >= TH_MAXE) return dc_unsupported(m, "CheckTransferHive %s: more than %d edges", hn, TH_MAXE);
        ThEdge *E = &th_e[ne];
        { int trc = tr_load(m, x->items[1], &E->t, why, sizeof why);
          if (trc == -2) return dc_unsupported(m, "CheckTransferHive %s: %s", hn, why);
          if (trc) return dc_invalid(m, "CheckTransferHive %s: %s", hn, why); }
        if ((E->src = th_mi(nm, E->t.a.name)) < 0 || (E->tgt = th_mi(nm, E->t.b.name)) < 0) return dc_invalid(m, "CheckTransferHive %s: Edge %s joins a non-member", hn, E->t.name);
        if (th_tab(m, E->t.phi, E->t.b.xs, E->t.a.xs, E->phi) || th_tab(m, E->t.iota, E->t.a.ms, E->t.b.ms, E->iota)) return dc_invalid(m, "CheckTransferHive %s: Edge %s maps are not total", hn, E->t.name);
        const DcCarrier *XB = &m->car[E->t.b.xs], *MA = &m->car[E->t.a.ms];
        for (size_t b = 0; b < XB->n; b++) for (size_t a = 0; a < MA->n; a++) {
            DcRat dd; tr_dist(0, tr_resp(m, &E->t.a, m->car[E->t.a.xs].elems[E->phi[b]], MA->elems[a]), tr_resp(m, &E->t.b, XB->elems[b], m->car[E->t.b.ms].elems[E->iota[a]]), &dd, &ovf);
            if (dd.n) return th_fail(m, q, hn, dc_form("Witness", dc_form("InexactEdge", dc_sym(E->t.name), NULL), dc_form("State", sx_copy(XB->elems[b]), NULL), dc_form("Method", sx_copy(MA->elems[a]), NULL), NULL));
        }
        ne++;
    }
    if (gfrom >= 0) {   /* wx-ex3-graded: transport the declared gauge, then the usual checks run on the transported gauges */
        Sx *wit = NULL; int grc = th_gfrom(m, d, nm, gfrom, hn, &wit, why, sizeof why);
        if (grc == 1) return th_fail(m, q, hn, wit);
        if (grc == -2) return dc_unsupported(m, "CheckTransferHive: %s", why);
        if (grc) return dc_invalid(m, "CheckTransferHive: %s", why);
    }
    for (int e = 0; e < ne; e++) {   /* intertwining: every gauge element on either end has a partner on the other */
        const ThEdge *E = &th_e[e]; const ThMem *A = &th_m[E->src], *B = &th_m[E->tgt];
        for (int side = 0; side < 2; side++) {
            const ThMem *P = side ? A : B, *O = side ? B : A;
            for (int i = 0; i < P->ng; i++) {
                int ok = 0;
                for (int j = 0; j < O->ng && !ok; j++) ok = side ? th_inter(E, A, B, &P->g[i], &O->g[j]) : th_inter(E, A, B, &O->g[j], &P->g[i]);
                if (!ok) return th_fail(m, q, hn, dc_form("Witness", dc_form("NotIntertwined", dc_sym(E->t.name), NULL), dc_form("Member", dc_sym(P->sys.name), NULL),
                                                       dc_form("States", th_ent(m, P->sys.xs, P->g[i].s), NULL), dc_form("Methods", th_ent(m, P->sys.ms, P->g[i].a), NULL), NULL));
            }
        }
    }
    Sx *hols = dc_form("Value", NULL); int ncyc = 0;
    for (size_t i = 2; i < d->n; i++) if (sx_head_is(d->items[i], "Cycle")) {
        const Sx *x = d->items[i]; int k = (int)x->n - 1, cyc[TH_MAXM * 4], eix[TH_MAXM * 4];
        if (k < 2 || k > TH_MAXM * 4) { sx_free(hols); return dc_invalid(m, "CheckTransferHive %s: a Cycle needs 2 or more members", hn); }
        for (int j = 0; j < k; j++) if (x->items[j + 1]->kind != SX_SYM || (cyc[j] = th_mi(nm, x->items[j + 1]->text)) < 0) { sx_free(hols); return dc_invalid(m, "CheckTransferHive %s: Cycle entry %d is not a member", hn, j + 1); }
        for (int j = 0; j < k; j++) {
            eix[j] = -1;
            for (int e = 0; e < ne && eix[j] < 0; e++) if (th_e[e].src == cyc[j] && th_e[e].tgt == cyc[(j + 1) % k]) eix[j] = e;
            if (eix[j] < 0) { sx_free(hols); return dc_invalid(m, "CheckTransferHive %s: no Edge from %s to %s on the Cycle", hn, th_m[cyc[j]].sys.name, th_m[cyc[(j + 1) % k]].sys.name); }
        }
        const ThMem *U = &th_m[cyc[0]]; Perm h;
        for (int s = 0; s < U->ns; s++) { int y = s; for (int j = k - 1; j >= 0; j--) y = th_e[eix[j]].phi[y]; h.s[s] = y; }
        for (int a = 0; a < U->na; a++) { int y = a; for (int j = 0; j < k; j++) y = th_e[eix[j]].iota[y]; h.a[a] = y; }
        Sx *ho = dc_form("Holonomy", sx_copy(x), dc_form("States", th_ent(m, U->sys.xs, h.s), NULL), dc_form("Methods", th_ent(m, U->sys.ms, h.a), NULL), NULL);
        /* spec Def 10.2: the holonomy (phi, iota) lies in the gauge when (phi, iota^-1) is in G */
        Perm hg; int bij = 1, hit[TH_MAXV] = {0};
        for (int s = 0; s < U->ns; s++) hg.s[s] = h.s[s];
        for (int a = 0; a < U->na; a++) { if (hit[h.a[a]]++) bij = 0; hg.a[h.a[a]] = a; }
        if (!bij || th_find(U, &hg) < 0) { sx_free(hols); return th_fail(m, q, hn, dc_form("Witness", ho, dc_form("OutsideGauge", dc_sym(U->sys.name), dc_form("Order", dc_int(U->ng), NULL), NULL), NULL)); }
        sx_push(hols, ho); ncyc++;
    }
    Sx *ord = dc_form("GaugeOrders", NULL);
    for (int i = 0; i < nm; i++) sx_push(ord, dc_form(th_m[i].sys.name, dc_int(th_m[i].ng), NULL));
    return dc_envelope(m, VERDICT_HOLDS, 1, dc_claim_of(q, "Literal"), th_subj(hn), hols,
                       dc_form("Evidence", dc_form("ExactEdges", dc_int(ne), NULL), dc_form("Intertwined", dc_sym("True"), NULL), dc_form("Cycles", dc_int(ncyc), NULL), ord, gfrom >= 0 ? th_gauges(m, nm) : NULL, NULL), NULL);
}
/* ---- KernelOf (spec 10.4, derived kernel hive of a transfer hive), crisp case.
 * Nodes are (member, state).  Member tolerance alpha(x, x') = 1 - max_m d(r(x, m), r(x', m)); an Edge T (A -> B)
 * gives the correspondence c(x, y) = 1 - max_m d(r_A(x, m), r_B(y, iota m)), d = RewardLawTV (wx-ex3-graded, see kd).
 * With (Saturate Gauge) the member tolerance is alpha^G(x, x') = max over the gauge group g of 1 - max_m d(r(x, m), r(x', g m)), and the cross block is
 * the crisp composite alpha_A o c o alpha_B.  Degrees other than 0/1 answer Unsupported (-2). */
static int kd(const DcModule *m, const TrSys *A, int x, const TrSys *B, int y, const int *f, int *out) {
    /* wx-ex3-graded: d is the RewardLawTV distance between response laws (spec Def 10.3 l.2851-2858, l.2784; doc03 oracle
     * hive.py kernel_hive), 0/1 for point responses; it was the ExpectedReward distance |r - r'|, which is not doc03's reading
     * (docs/EX3_GRADED_KERNEL.md).  A degree outside {0, 1} is outside Proposition 10.4 and answers -3, never rounded. */
    const DcCarrier *MA = &m->car[A->ms], *MB = &m->car[B->ms]; DcRat worst = rq(0, 1); int ovf = 0;
    for (size_t a = 0; a < MA->n; a++) {
        DcRat dd;
        if (tr_dist(0, tr_resp(m, A, m->car[A->xs].elems[x], MA->elems[a]), tr_resp(m, B, m->car[B->xs].elems[y], MB->elems[f ? f[a] : (int)a]), &dd, &ovf)) return -2;
        if (dc_rat_cmp(dd, worst) > 0) worst = dd;
    }
    if (ovf) return -2;
    if (dc_rat_cmp(worst, rq(1, 1)) >= 0) { *out = 0; return 0; }
    if (!worst.n) { *out = 1; return 0; }
    return -3;
}
int dc_kernel_of(const DcModule *m, const Sx *req, const char **names, int *cars, int *nvs, int *nmo, signed char H[64][64], char *why, size_t wn) {
    static unsigned char al[TH_MAXM][TH_MAXV][TH_MAXV], cc[TH_MAXV][TH_MAXV];
    tr_frag[0] = 0;   /* WX-TRANSFER-2: per request */
    int nm = 0, sat = 0, base[TH_MAXM], nn = 0, ngen[TH_MAXM] = {0}, rc, v, iot[TH_MAXV];
    if (!sx_head_is(req, "KernelOf") || req->n < 2 || req->items[1]->kind != SX_SYM) TR_FAIL(-1, "expected (KernelOf TransferHive (Saturate Gauge)?)");
    for (size_t i = 2; i < req->n; i++) {
        const Sx *o = req->items[i];
        if (sx_head_is(o, "Saturate") && o->n == 2 && sx_is_sym(o->items[1], "Gauge")) sat = 1;
        else TR_FAIL(-2, "KernelOf: only the (Saturate Gauge) option is evaluated");
    }
    const Sx *d = decl(m, "TransferHive", req->items[1]->text);
    if (!d) TR_FAIL(-1, "KernelOf: %s names no declared TransferHive", req->items[1]->text);
    const char *hn = d->items[1]->text;
    int gfrom = -1;   /* wx-ex3-graded: (GaugeFrom ..) transported as in CheckTransferHive */
    if (kid(d, "GaugeFrom") && kid(d, "Gauge")) TR_FAIL(-1, "KernelOf %s: declare either (Gauge ...) fields or one (GaugeFrom ...), not both", hn);
    for (size_t i = 2; i < d->n; i++) if (sx_head_is(d->items[i], "Member")) {
        const Sx *x = d->items[i];
        if (x->n != 2 || x->items[1]->kind != SX_SYM) TR_FAIL(-1, "KernelOf %s: expected (Member MethodSystem)", hn);
        if (nm >= TH_MAXM) TR_FAIL(-2, "KernelOf %s: more than %d members", hn, TH_MAXM);
        ThMem *M = &th_m[nm];
        if ((rc = tr_sys(m, x->items[1]->text, &M->sys, why, wn))) return rc;
        if (th_mi(nm, M->sys.name) >= 0) TR_FAIL(-1, "KernelOf %s: Member %s declared twice", hn, M->sys.name);
        M->ns = (int)m->car[M->sys.xs].n; M->na = (int)m->car[M->sys.ms].n;
        if (M->na > TH_MAXV || nn + M->ns > 64) TR_FAIL(-2, "KernelOf %s: more than 64 nodes", hn);
        M->ng = 1; for (int s = 0; s < M->ns; s++) M->g[0].s[s] = s; for (int a = 0; a < M->na; a++) M->g[0].a[a] = a;
        base[nm] = nn; nn += M->ns; names[nm] = M->sys.name; cars[nm] = M->sys.xs; nvs[nm] = M->ns; nm++;
    }
    if (nm < 2) TR_FAIL(-1, "KernelOf %s: needs at least two Members", hn);
    if (sat) {
        for (size_t i = 2; i < d->n; i++) if (sx_head_is(d->items[i], "Gauge") || sx_head_is(d->items[i], "GaugeFrom")) {
            const Sx *x = d->items[i]; int mi, seen[TH_MAXV];
            if (x->n < 3 || !th_syms(x) || (mi = th_mi(nm, x->items[1]->text)) < 0) TR_FAIL(-1, "KernelOf %s: expected (%s Member Symmetry ...)", hn, x->items[0]->text);
            if (sx_head_is(x, "GaugeFrom")) { if (gfrom >= 0) TR_FAIL(-1, "KernelOf %s: more than one (GaugeFrom ...)", hn); gfrom = mi; }
            ThMem *M = &th_m[mi];
        for (size_t g = 2; g < x->n; g++) {   /* WX-TRANSFER-2: (Gauge Member Symmetry ...), doc03 FullGauge: each symmetry generates the gauge group */
        const char *syn = x->items[g]->text; const Sx *sy = decl(m, "Symmetry", syn);
            if (!sy || !arg1(sy, "Of") || strcmp(arg1(sy, "Of"), M->sys.name)) TR_FAIL(-1, "KernelOf %s: Symmetry %s is not declared Of %s", hn, syn, M->sys.name);
            if (ngen[mi] >= TH_MAXG) TR_FAIL(-2, "KernelOf %s: too many gauge generators", hn);
            Perm *p = &th_gen[mi][ngen[mi]];
            if (th_tab(m, arg1(sy, "States"), M->sys.xs, M->sys.xs, p->s) || th_tab(m, arg1(sy, "Methods"), M->sys.ms, M->sys.ms, p->a)) TR_FAIL(-1, "KernelOf %s: Symmetry %s maps are not total", hn, syn);
            memset(seen, 0, sizeof seen); for (int a = 0; a < M->na; a++) seen[p->a[a]]++;
            for (int a = 0; a < M->na; a++) if (seen[a] != 1) TR_FAIL(-1, "KernelOf %s: Symmetry %s: Methods map is not a bijection", hn, syn);
            const DcCarrier *X = &m->car[M->sys.xs], *A = &m->car[M->sys.ms];
            for (int s = 0; s < M->ns; s++) for (int a = 0; a < M->na; a++)
                if (!sx_equal(tr_resp(m, &M->sys, X->elems[p->s[s]], A->elems[p->a[a]]), tr_resp(m, &M->sys, X->elems[s], A->elems[a])))
                    TR_FAIL(-1, "KernelOf %s: Symmetry %s does not preserve the response of %s", hn, syn, M->sys.name);
            ngen[mi]++; }
        }
        for (int i = 0; i < nm; i++) {
            ThMem *M = &th_m[i];
            for (int g = 0; g < M->ng; g++) for (int j = 0; j < ngen[i]; j++) {
                Perm p; const Perm *G = &th_gen[i][j];
                for (int s = 0; s < M->ns; s++) p.s[s] = G->s[M->g[g].s[s]];
                for (int a = 0; a < M->na; a++) p.a[a] = G->a[M->g[g].a[a]];
                if (th_find(M, &p) < 0) { if (M->ng >= TH_MAXG) TR_FAIL(-2, "KernelOf %s: gauge group above %d elements", hn, TH_MAXG); M->g[M->ng++] = p; }
            }
        }
        if (gfrom >= 0) {   /* wx-ex3-graded */
            Sx *wit = NULL; int grc = th_gfrom(m, d, nm, gfrom, hn, &wit, why, wn);
            if (grc == 1) { sx_free(wit); TR_FAIL(-2, "KernelOf %s: GaugeFrom: the gauge transported around a Cycle does not return the declared gauge (CheckTransferHive %s refutes it)", hn, hn); }
            if (grc) return grc;
        }
    }
    for (int a = 0; a < 64; a++) for (int b = 0; b < 64; b++) H[a][b] = -1;
    for (int i = 0; i < nm; i++) {
        ThMem *M = &th_m[i];
        for (int x = 0; x < M->ns; x++) for (int y = 0; y < M->ns; y++) {
            int best = 0;
            for (int g = 0; g < (sat ? M->ng : 1); g++) {
                rc = kd(m, &M->sys, x, &M->sys, y, M->g[g].a, &v);
                if (rc == -2) TR_FAIL(-2, "KernelOf %s: member tolerances need rational responses", hn);
                if (rc == -3) TR_FAIL(-2, "KernelOf %s: graded member tolerance (a degree outside {0, 1} is outside the hypotheses of Proposition 10.4)", hn);
                best |= v;
            }
            al[i][x][y] = (unsigned char)best; H[base[i] + x][base[i] + y] = (signed char)best;
        }
    }
    for (size_t k = 2; k < d->n; k++) if (sx_head_is(d->items[k], "Edge")) {
        const Sx *x = d->items[k]; TrT t; int i, j;
        if (x->n != 2) TR_FAIL(-1, "KernelOf %s: expected (Edge Transfer)", hn);
        if ((rc = tr_load(m, x->items[1], &t, why, wn))) return rc;
        if ((i = th_mi(nm, t.a.name)) < 0 || (j = th_mi(nm, t.b.name)) < 0 || i == j) TR_FAIL(-1, "KernelOf %s: Edge %s must join two distinct members", hn, t.name);
        if (th_tab(m, t.iota, t.a.ms, t.b.ms, iot)) TR_FAIL(-1, "KernelOf %s: Edge %s pushforward is not total", hn, t.name);
        const ThMem *A = &th_m[i], *B = &th_m[j];
        /* review-2 F5: Proposition 10.4 hypotheses.  The pushforward must be a bijection of methods (it is a Map
         * M_A -> M_B, so state-independent by construction) and the edge must be exact (zero defect everywhere). */
        {
            int seen[TH_MAXV], phi[TH_MAXV], ovf = 0;
            if (A->na != B->na) TR_FAIL(-2, "KernelOf %s: Edge %s pushforward is not bijective (%d methods to %d); Proposition 10.4 hypotheses only", hn, t.name, A->na, B->na);
            memset(seen, 0, sizeof seen); for (int a = 0; a < A->na; a++) seen[iot[a]]++;
            for (int a = 0; a < B->na; a++) if (seen[a] != 1) TR_FAIL(-2, "KernelOf %s: Edge %s pushforward is not bijective; Proposition 10.4 hypotheses only", hn, t.name);
            if (th_tab(m, t.phi, t.b.xs, t.a.xs, phi)) TR_FAIL(-1, "KernelOf %s: Edge %s pullback is not total", hn, t.name);
            const DcCarrier *XA = &m->car[t.a.xs], *XB = &m->car[t.b.xs], *MA = &m->car[t.a.ms], *MB = &m->car[t.b.ms];
            for (int b = 0; b < B->ns; b++) for (int a = 0; a < A->na; a++) {
                DcRat dd; tr_dist(0, tr_resp(m, &t.a, XA->elems[phi[b]], MA->elems[a]), tr_resp(m, &t.b, XB->elems[b], MB->elems[iot[a]]), &dd, &ovf);
                if (ovf) TR_FAIL(-2, "KernelOf %s: Edge %s defect overflows", hn, t.name);
                if (dd.n) TR_FAIL(-2, "KernelOf %s: Edge %s is not exact (nonzero defect); Proposition 10.4 hypotheses only", hn, t.name);
            }
        }
        for (int a = 0; a < A->ns; a++) for (int b = 0; b < B->ns; b++) {
            rc = kd(m, &t.a, a, &t.b, b, iot, &v);
            if (rc == -2) TR_FAIL(-2, "KernelOf %s: correspondences need rational responses", hn);
            if (rc == -3) TR_FAIL(-2, "KernelOf %s: graded correspondence on Edge %s (a degree outside {0, 1} is outside the hypotheses of Proposition 10.4)", hn, t.name);
            cc[a][b] = (unsigned char)v;
        }
        for (int a = 0; a < A->ns; a++) for (int b = 0; b < B->ns; b++) {
            int val = cc[a][b];
            if (sat) { val = 0; for (int u = 0; u < A->ns; u++) for (int w = 0; w < B->ns; w++) if (al[i][a][u] && cc[u][w] && al[j][w][b]) val = 1; }
            int P = base[i] + a, Q = base[j] + b;
            if (H[P][Q] >= 0 && H[P][Q] != val) TR_FAIL(-2, "KernelOf %s: conflicting edges between %s and %s", hn, A->sys.name, B->sys.name);
            H[P][Q] = H[Q][P] = (signed char)val;
        }
    }
    *nmo = nm;
    return 0;
}
/* review-1 F4: (KernelOf TransferHive (Saturate Gauge)?) as a request.  Checked, with a construction certificate:
 * the member list, every node, and every block-kernel entry (Kernel 1 = related, 0 = not, Unmeasured = no edge). */
static Sx *tr_kernelof(DcRun *r, const Sx *q) {
    DcModule *m = r->m; char why[300]; const char *names[TH_MAXM]; int cars[TH_MAXM], nvs[TH_MAXM], nm = 0, base[TH_MAXM], nn = 0;
    static signed char H[64][64];
    int rc = dc_kernel_of(m, q, names, cars, nvs, &nm, H, why, sizeof why);
    if (rc == -1) return dc_invalid(m, "%s", why);
    if (rc) return dc_unsupported(m, "%s", why);
    Sx *mem = dc_form("Members", NULL), *nodes = dc_form("Nodes", NULL), *ent = dc_form("Entries", NULL);
    for (int i = 0; i < nm; i++) {
        base[i] = nn; nn += nvs[i];
        sx_push(mem, dc_form("Member", dc_sym(names[i]), dc_sym(m->car[cars[i]].name), dc_form("States", dc_int((long)nvs[i]), NULL), NULL));
        for (int v = 0; v < nvs[i]; v++) sx_push(nodes, dc_form("Node", dc_sym(names[i]), sx_copy(m->car[cars[i]].elems[v]), NULL));
    }
    long ones = 0, unm = 0;
    for (int i = 0; i < nm; i++) for (int j = i; j < nm; j++) for (int a = 0; a < nvs[i]; a++) for (int b = 0; b < nvs[j]; b++) {
        int P = base[i] + a, Q = base[j] + b; if (P > Q) continue;
        Sx *e = dc_form("Entry", dc_form("Node", dc_sym(names[i]), sx_copy(m->car[cars[i]].elems[a]), NULL),
                        dc_form("Node", dc_sym(names[j]), sx_copy(m->car[cars[j]].elems[b]), NULL),
                        H[P][Q] < 0 ? dc_sym("Unmeasured") : dc_int((long)H[P][Q]), NULL);
        if (H[P][Q] < 0) unm++; else if (H[P][Q]) ones++;
        sx_push(ent, e);
    }
    Sx *subj = dc_form("Subject", dc_form("TransferHive", sx_copy(q->items[1]), NULL), NULL);
    Sx *val = dc_form("Value", dc_form("KernelHive", mem, NULL), NULL);
    Sx *ev = dc_form("Evidence", dc_form("Construction", dc_form("Kind", dc_sym("KernelOf"), NULL), nodes, ent,
                     dc_form("Related", dc_int(ones), NULL), dc_form("Unmeasured", dc_int(unm), NULL), NULL), NULL);
    return dc_envelope(m, VERDICT_HOLDS, 1, dc_claim_of(q, "Literal"), subj, val, ev, NULL);
}
/* ---- WX-FINDTRANSFERS (t-2026-12-16-mettadinc-wx-findtransfers; doc03 s5.5, s5.8, s5.12-5.13; registry entries
 * FindTransfers and TransportSkill).  Beyond release only, on the transfer table engine: carriers and responses must be
 * finite and enumerated (tr_sys), and every map value is read from a Table/Cases row or evaluated by tr_apply; a value
 * outside the engine fragment makes the whole request Unsupported (tr_frag), never a partial answer.  Result shapes are
 * ours (Candidate/Excluded, TransportedSkill/Changed).
 *   (FindTransfers S T (Candidates (phi iota)...) [(Within d)] [(Metric M)]): every candidate is checked as the
 *     Transfer (Source S) (Target T) (StatePullback phi) (MethodPushforward iota) would be by CheckTransfer: total maps,
 *     observers of T preserved, defect <= d (default 0).  Checked, listing the exact candidates with their count; each
 *     other candidate is listed under Excluded with one defect certificate (the CheckTransfer witness).  An empty
 *     result is Checked with Count 0, not Refuted: doc03 gives a search no refutation reading.
 *   (TransportSkill X pi): X is a Transfer name, or (Output D Transfer) for a Checked CheckTransfer or ComposeTransfers
 *     Derive; the transfer must be exact (defect 0).  pi : X_S -> M_S.  The transported skill is
 *     pi'(y) = iota(pi(phi y)) for every target state y; Checked iff r_T(y, pi'(y)) = r_S(phi y, pi(phi y)) at every y
 *     (checked state by state here, not assumed from the premise).  When source and target share their carriers the
 *     result also lists the states where pi' differs from pi (doc03 s5.8: 5 of 21 for greedy-A, 21 for always-up) and,
 *     as a comparison that is not certified (doc03 s5.12), the states where r_T(y, pi'(y)) differs from r_S(y, pi(y))
 *     (Table 14: none for greedy-A, 12 for always-up). */
/* defect of candidate (phi, iota) from S to T: 0 ok, 1 not a transfer (witness in *w), <0 fragment/invalid (why) */
static int tr_cand(const DcModule *m, TrT *t, int met, DcRat *worst, Sx **w, char *why, size_t wn) {
    const DcCarrier *XB = &m->car[t->b.xs], *MA = &m->car[t->a.ms]; int ovf = 0;
    *w = NULL; *worst = rq(0, 1);
    for (size_t i = 0; i < XB->n; i++) { const Sx *pb = tr_apply(m, t->phi, XB->elems[i]);
        if (!in_car(m, t->a.xs, pb)) { if (tr_frag[0]) TR_FAIL(-1, "x");
            *w = dc_form("NotTotal", dc_form("StatePullback", dc_sym(t->phi), NULL), dc_form("State", sx_copy(XB->elems[i]), NULL), NULL); return 1; } }
    for (size_t j = 0; j < MA->n; j++) { const Sx *ia = tr_apply(m, t->iota, MA->elems[j]);
        if (!in_car(m, t->b.ms, ia)) { if (tr_frag[0]) TR_FAIL(-1, "x");
            *w = dc_form("NotTotal", dc_form("MethodPushforward", dc_sym(t->iota), NULL), dc_form("Method", sx_copy(MA->elems[j]), NULL), NULL); return 1; } }
    for (size_t k = 2; k < t->b.d->n; k++) {
        const Sx *o = t->b.d->items[k], *oa = NULL;
        if (!sx_head_is(o, "Observe")) continue;
        if (o->n != 3 || o->items[1]->kind != SX_SYM || o->items[2]->kind != SX_SYM) TR_FAIL(-1, "MethodSystem %s: expected (Observe name Map)", t->b.name);
        for (size_t j = 2; j < t->a.d->n && !oa; j++) if (sx_head_is(t->a.d->items[j], "Observe") && t->a.d->items[j]->n == 3 && sx_equal(t->a.d->items[j]->items[1], o->items[1])) oa = t->a.d->items[j];
        if (!oa) TR_FAIL(-1, "observer %s of %s is not declared on %s", o->items[1]->text, t->b.name, t->a.name);
        for (size_t i = 0; i < XB->n; i++) {
            const Sx *b = XB->elems[i], *pb = tr_apply(m, t->phi, b), *vb = tr_apply(m, o->items[2]->text, b), *va = tr_apply(m, oa->items[2]->text, pb);
            if (!va || !vb) TR_FAIL(-1, "observer %s has no value at some state", o->items[1]->text);
            if (!sx_equal(va, vb)) { *w = dc_form("Witness", dc_form("Observer", sx_copy(o->items[1]), NULL), dc_form("State", sx_copy(b), NULL), dc_form("Pulled", sx_copy(pb), NULL),
                                                  dc_form("Source", sx_copy(va), NULL), dc_form("Target", sx_copy(vb), NULL), NULL); return 1; }
        }
    }
    size_t wi = 0, wj = 0;
    for (size_t i = 0; i < XB->n; i++) for (size_t j = 0; j < MA->n; j++) {
        const Sx *b = XB->elems[i], *a = MA->elems[j], *pb = tr_apply(m, t->phi, b), *ia = tr_apply(m, t->iota, a), *ra = tr_resp(m, &t->a, pb, a), *rb = tr_resp(m, &t->b, b, ia); DcRat d;
        if (!ra || !rb) TR_FAIL(-1, "a response has no value at some (state, method)");
        if (tr_dist(met, ra, rb, &d, &ovf)) TR_FAIL(-2, "ExpectedReward needs rational responses");
        if (dc_rat_cmp(d, *worst) > 0) { *worst = d; wi = i; wj = j; }
    }
    if (ovf) TR_FAIL(-2, "rational overflow");
    if (worst->n) {
        const Sx *b = XB->elems[wi], *a = MA->elems[wj], *pb = tr_apply(m, t->phi, b), *ia = tr_apply(m, t->iota, a);
        *w = dc_form("Witness", dc_form("State", sx_copy(b), NULL), dc_form("Method", sx_copy(a), NULL), dc_form("Pushed", sx_copy(ia), NULL),
                     dc_form("SourceResponse", sx_copy(tr_resp(m, &t->a, pb, a)), NULL), dc_form("TargetResponse", sx_copy(tr_resp(m, &t->b, b, ia)), NULL),
                     dc_form("Defect", rsx(*worst), NULL), NULL);
    }
    return 0;
}
static Sx *tr_find(DcRun *r, const Sx *q) {
    DcModule *m = r->m; char why[300]; TrT t; int hw = 0; DcRat win;
    if (q->n < 4 || q->items[1]->kind != SX_SYM || q->items[2]->kind != SX_SYM || !sx_head_is(q->items[3], "Candidates") || q->items[3]->n < 2)
        return dc_invalid(m, "FindTransfers: expected (FindTransfers Source Target (Candidates (StatePullback MethodPushforward)...) (Within d)? (Metric M)?)");
    int met = tr_metric(q, 4, &hw, &win);
    if (met == -1) return dc_invalid(m, "FindTransfers: options must be (Within d) or (Metric Name)");
    if (met == -2) return dc_unsupported(m, "FindTransfers: only the RewardLawTV and ExpectedReward metrics are evaluated");
    if (met == -4) return dc_invalid(m, "FindTransfers: (Within d) needs one nonnegative rational bound d");
    memset(&t, 0, sizeof t);
    int rc = tr_sys(m, q->items[1]->text, &t.a, why, sizeof why); if (!rc) rc = tr_sys(m, q->items[2]->text, &t.b, why, sizeof why);
    if (rc == -2) return dc_unsupported(m, "FindTransfers: %s", why);
    if (rc) return dc_invalid(m, "FindTransfers: %s", why);
    const Sx *cs = q->items[3];
    Sx *found = dc_form("Candidates", NULL), *excl = dc_form("Excluded", NULL); long nf = 0;
    for (size_t c = 1; c < cs->n; c++) {
        const Sx *p = cs->items[c];
        if (p->kind != SX_LIST || p->n != 2 || p->items[0]->kind != SX_SYM || p->items[1]->kind != SX_SYM || !decl(m, "Map", p->items[0]->text) || !decl(m, "Map", p->items[1]->text)) {
            sx_free(found); sx_free(excl); return dc_invalid(m, "FindTransfers: candidate %zu must be (StatePullback MethodPushforward), two declared Map names", c); }
        t.phi = p->items[0]->text; t.iota = p->items[1]->text; t.name = t.phi;
        DcRat d; Sx *w = NULL; int k = tr_cand(m, &t, met, &d, &w, why, sizeof why);
        if (k < 0) { sx_free(found); sx_free(excl); sx_free(w); return k == -2 ? dc_unsupported(m, "FindTransfers: %s", why) : dc_invalid(m, "FindTransfers: %s", why); }
        Sx *cd = dc_form("Candidate", dc_form("StatePullback", dc_sym(t.phi), NULL), dc_form("MethodPushforward", dc_sym(t.iota), NULL), NULL);
        if (!k && (hw ? dc_rat_cmp(d, win) <= 0 : !d.n)) { sx_push(cd, dc_form("Defect", rsx(d), NULL)); sx_push(found, cd); nf++; sx_free(w); }
        else { sx_push(cd, w); sx_push(excl, cd); }
    }
    Sx *val = dc_form("Value", found, dc_form("Count", dc_int(nf), NULL), dc_form("Of", dc_int((long)(cs->n - 1)), NULL), dc_form("Metric", dc_sym(METN[met]), NULL), NULL);
    if (hw) { sx_push(val, dc_form("Within", rsx(win), NULL)); }   /* FindTransfers echoes its tolerance (braced: keeps the D1 mutant site above unique) */
    Sx *subj = dc_form("Subject", dc_form("Source", dc_sym(t.a.name), NULL), dc_form("Target", dc_sym(t.b.name), NULL), NULL);
    return dc_envelope(m, VERDICT_HOLDS, 1, dc_claim_of(q, "Literal"), subj, val, dc_form("Evidence", excl, dc_form("Pairs", dc_int((long)(m->car[t.b.xs].n * m->car[t.a.ms].n)), NULL), NULL), NULL);
}
static const Sx *tr_entry(const Sx *ents, const Sx *k) {   /* (Entries (Map k v)...) lookup */
    for (size_t i = 1; ents && i < ents->n; i++) { const Sx *e = ents->items[i]; if (sx_head_is(e, "Map") && e->n == 3 && sx_equal(e->items[1], k)) return e->items[2]; }
    return NULL;
}
static Sx *tr_transport(DcRun *r, const Sx *q) {
    DcModule *m = r->m; char why[300]; TrT t; memset(&t, 0, sizeof t);
    if (q->n != 3 || q->items[2]->kind != SX_SYM) return dc_invalid(m, "TransportSkill: expected (TransportSkill Transfer|(Output D Transfer) SkillMap)");
    const Sx *x = q->items[1], *ents_p = NULL, *ents_i = NULL; const char *via = NULL;
    if (x->kind == SX_SYM) {   /* a declared Transfer: checked here (exact, RewardLawTV) */
        int rc = tr_load(m, x, &t, why, sizeof why);
        if (rc == -2) return dc_unsupported(m, "TransportSkill: %s", why);
        if (rc) return dc_invalid(m, "TransportSkill: %s", why);
        DcRat d; Sx *w = NULL; int k = tr_cand(m, &t, 0, &d, &w, why, sizeof why); sx_free(w);
        if (k < 0) return k == -2 ? dc_unsupported(m, "TransportSkill: %s", why) : dc_invalid(m, "TransportSkill: %s", why);
        if (k || d.n) return dc_invalid(m, "TransportSkill: Transfer %s is not exact (CheckTransfer %s is not Checked with defect 0); a skill is transported along a checked transfer only", t.name, t.name);
        via = t.name;
    } else {
        if (!sx_head_is(x, "Output") || x->n != 3 || x->items[1]->kind != SX_SYM || !sx_is_sym(x->items[2], "Transfer")) return dc_invalid(m, "TransportSkill: the transfer must be a Transfer name or (Output D Transfer)");
        int dv = dc_find_derive(m, x->items[1]->text);
        if (dv < 0) return dc_name_imported(m->source, x->items[1]->text) ? dc_unsupported(m, "TransportSkill: %s is an imported Derive; the import inliner copies only Carrier/Map/Tolerance", x->items[1]->text)
                                                                          : dc_invalid(m, "TransportSkill: %s names no declared Derive", x->items[1]->text);
        const Sx *res = dc_run_derive(r, dv);
        if (!res) return dc_invalid(m, "TransportSkill: Derive %s: cyclic reference", x->items[1]->text);
        DcStatus st = dc_result_status(res);
        if (st == DC_UNSUPPORTED) return dc_unsupported(m, "TransportSkill: premise Derive %s is Unsupported", x->items[1]->text);
        const Sx *cl = kid(res, "Claim"), *rqq = cl && cl->n >= 2 ? cl->items[1] : NULL, *v = kid(res, "Value"), *df = NULL; DcRat dd;
        if (!rqq || !(sx_head_is(rqq, "CheckTransfer") || sx_head_is(rqq, "ComposeTransfers"))) return dc_invalid(m, "TransportSkill: premise %s is not a CheckTransfer or ComposeTransfers", x->items[1]->text);
        if (st != DC_CHECKED) return dc_invalid(m, "TransportSkill: premise %s is %s, not Checked", x->items[1]->text, dc_status_name(st));
        const Sx *ct = sx_head_is(rqq, "ComposeTransfers") ? kid(v, "Transfer") : NULL;
        df = kid(ct ? ct : v, "Defect");
        if (!df || df->n != 2 || dc_sx_rat(df->items[1], &dd)) return dc_invalid(m, "TransportSkill: premise %s carries no (Defect d)", x->items[1]->text);
        if (dd.n) return dc_unsupported(m, "TransportSkill: premise %s has defect %ld/%ld; the certified equality needs an exact transfer (defect 0)", x->items[1]->text, (long)dd.n, (long)dd.d);
        int rc;
        if (!ct) {
            rc = tr_load(m, rqq->items[1], &t, why, sizeof why);
        } else {
            ents_p = kid(kid(ct, "StatePullback"), "Entries"); ents_i = kid(kid(ct, "MethodPushforward"), "Entries");
            const char *sn = arg1(ct, "Source"), *tn = arg1(ct, "Target");
            if (!ents_p || !ents_i || !sn || !tn) return dc_invalid(m, "TransportSkill: premise %s carries no composite transfer", x->items[1]->text);
            rc = tr_sys(m, sn, &t.a, why, sizeof why); if (!rc) rc = tr_sys(m, tn, &t.b, why, sizeof why);
        }
        if (rc == -2) return dc_unsupported(m, "TransportSkill: %s", why);
        if (rc) return dc_invalid(m, "TransportSkill: %s", why);
        via = x->items[1]->text;
    }
    const char *pi = q->items[2]->text;
    if (!decl(m, "Map", pi)) return dc_invalid(m, "TransportSkill: %s names no declared Map (the skill)", pi);
    const DcCarrier *XT = &m->car[t.b.xs]; int same = t.a.xs == t.b.xs && t.a.ms == t.b.ms;
    Sx *tab = dc_form("Entries", NULL), *chg = dc_form("States", NULL), *rchg = dc_form("States", NULL); long nchg = 0, nrchg = 0;
    for (size_t i = 0; i < XT->n; i++) {
        const Sx *y = XT->elems[i], *py = ents_p ? tr_entry(ents_p, y) : tr_apply(m, t.phi, y);
        const Sx *s = in_car(m, t.a.xs, py) ? tr_apply(m, pi, py) : NULL;
        if (!py || !in_car(m, t.a.xs, py)) { sx_free(tab); sx_free(chg); sx_free(rchg); return dc_invalid(m, "TransportSkill: the transfer's state pullback has no source state at a target state"); }
        if (!in_car(m, t.a.ms, s)) { char *ps = sx_print(py); Sx *e = dc_invalid(m, "TransportSkill: skill %s has no method of %s at state %s", pi, t.a.name, ps); free(ps); sx_free(tab); sx_free(chg); sx_free(rchg); return e; }
        const Sx *ns = ents_i ? tr_entry(ents_i, s) : tr_apply(m, t.iota, s);
        if (!in_car(m, t.b.ms, ns)) { sx_free(tab); sx_free(chg); sx_free(rchg); return dc_invalid(m, "TransportSkill: the transfer's method pushforward has no target method at a skill value"); }
        const Sx *rs = tr_resp(m, &t.a, py, s), *rt = tr_resp(m, &t.b, y, ns); DcRat d; int ovf = 0;
        if (!rs || !rt || tr_dist(0, rs, rt, &d, &ovf) || d.n) {   /* the certified equality fails: never Checked */
            char *ys = sx_print(y); Sx *e = dc_invalid(m, "TransportSkill: the transported skill does not earn the pulled-back response at %s; the transfer is not exact there", ys); free(ys); sx_free(tab); sx_free(chg); sx_free(rchg); return e; }
        sx_push(tab, dc_form("Map", sx_copy(y), sx_copy(ns), NULL));
        if (same) {
            const Sx *o = tr_apply(m, pi, y); if (!sx_equal(o, ns)) { sx_push(chg, sx_copy(y)); nchg++; }
            const Sx *ro = in_car(m, t.a.ms, o) ? tr_resp(m, &t.a, y, o) : NULL; DcRat e; int ov2 = 0;   /* same-state reward: a comparison, not certified (doc03 s5.12) */
            if (!ro || tr_dist(0, ro, rt, &e, &ov2) || e.n) { sx_push(rchg, sx_copy(y)); nrchg++; }
        }
    }
    Sx *val = dc_form("Value", dc_form("TransportedSkill", dc_form("Source", dc_sym(t.a.name), NULL), dc_form("Target", dc_sym(t.b.name), NULL), tab, NULL), NULL);
    if (same) {
        sx_push(val, dc_form("Changed", dc_form("Comparison", dc_sym(pi), NULL), dc_form("Count", dc_int(nchg), NULL), dc_form("Of", dc_int((long)XT->n), NULL), chg, NULL));
        sx_push(val, dc_form("SameStateReward", dc_form("Comparison", dc_sym(pi), NULL), dc_form("Differs", dc_int(nrchg), NULL), dc_form("Of", dc_int((long)XT->n), NULL), rchg, NULL));
    } else { sx_free(chg); sx_free(rchg); }
    Sx *subj = dc_form("Subject", dc_form("Skill", dc_sym(pi), NULL), dc_form("Via", dc_sym(via), NULL), dc_form("Source", dc_sym(t.a.name), NULL), dc_form("Target", dc_sym(t.b.name), NULL), NULL);
    return dc_envelope(m, VERDICT_HOLDS, 1, dc_claim_of(q, "Literal"), subj, val,
                       dc_form("Evidence", dc_form("Certified", dc_form("Rule", dc_sym("PulledBackResponse"), NULL), dc_form("States", dc_int((long)XT->n), NULL), NULL), NULL), NULL);
}
static Sx *tr_req(DcRun *r, const Sx *q, const char *h);
/* WX-TRANSFER-2: a request during which a map evaluation met a fragment limit (tr_frag) answers Unsupported with that
 * reason, whatever the engine concluded from the remaining values (no definitive answer from partial tables). */
Sx *dc_req_transfers(DcRun *r, const Sx *q, const char *h) {
    tr_frag[0] = 0;
    Sx *res = tr_req(r, q, h);
    const Sx *st = NULL;
    for (size_t i = 1; res && res->kind == SX_LIST && i < res->n && !st; i++) if (sx_head_is(res->items[i], "Status")) st = res->items[i];
    if (tr_frag[0] && !(st && st->n == 2 && sx_is_sym(st->items[1], "Unsupported"))) { sx_free(res); return dc_unsupported(r->m, "%s: %s", h, tr_frag); }
    return res;
}
static Sx *tr_req(DcRun *r, const Sx *q, const char *h) {
    if (!strcmp(h, "KernelOf")) return tr_kernelof(r, q);
    if (!strcmp(h, "CheckTransferHive")) return tr_hive(r, q);
    if (!strcmp(h, "CheckTransfer")) return tr_check(r, q);
    if (!strcmp(h, "CheckValuePullback")) return tr_vpb(r, q);
    if (!strcmp(h, "LibraryGap")) return tr_gap(r, q);
    if (!strcmp(h, "ComposeTransfers")) return tr_compose(r, q);
    if (!strcmp(h, "FindTransfers")) return tr_find(r, q);   /* WX-FINDTRANSFERS */
    if (!strcmp(h, "TransportSkill")) return tr_transport(r, q);
    return dc_unsupported(r->m, "%s is not evaluated yet in the M6 Transfers subset", h);
}
