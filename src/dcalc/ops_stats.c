/* T-STATS (worked examples step 13, beyond release only): the Statistics library's
 * CheckStatistic request (doc05 Definition 3.1, l.477-527; Proposition 4.3 for Lift).
 * Each obligation (closed, step, read, merge) is negated and decided by our own exact
 * procedure over linear rational arithmetic with Booleans and enumerated symbols:
 * Bool/symbol enumeration, If/Min/Max/disjunction splitting, Fourier-Motzkin over DcQ.
 * No floating point.  All unsat: Conditional on (TrustedBackend dcalc-lra ..); a model:
 * Refuted only after an independent replay by substitution.  See docs/STATISTICS.md. */
#include "ops_stats.h"
#include "ops_lra.h"
#include "qrat.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdarg.h>

#define ST_MAXV 24          /* rational variables per obligation */
#define ST_MAXB 24          /* Bool + symbol variables per obligation */
#define ST_BRANCH_CAP 100000L
#define ST_FM_CAP 20000

enum { S_RAT, S_BOOL, S_SYM, S_TUP };
enum { K_NUM, K_BOOL, K_SYM, K_RV, K_BV, K_SV, K_ADD, K_MULC, K_MIN, K_MAX, K_ITE,
       K_LE, K_LT, K_EQ, K_AND, K_OR, K_NOT, K_TUP, K_LIN };
typedef struct T { int k, sort, v, n; DcQ q; const char *s; struct T **a;
                   int lop; DcQ *lc; DcQ lk; } T;   /* K_LIN: sum lc[i]*x_i + lk  (lop 0: <= 0, 1: < 0) */

typedef struct {
    const Sx *all, *mod, *cur;        /* every form; the requesting module; the module names resolve in */
    char err[400]; int bad;           /* bad 1: Unsupported, 2: InvalidInput, 3: Unknown */
    T **pool; size_t np, cp;          /* every term, freed at the end */
    int nrv; char rvname[ST_MAXV][48];
    int nbv; char bvname[ST_MAXB][48]; int bvsym[ST_MAXB]; const Sx *bvdom[ST_MAXB];
    long branches; int ovf;
    int fm2;                          /* T-LS-MOTIVATION: 1 selects fm2 (set only by the ops_lra.h interface) */
} St;

static void st_fail(St *s, int kind, const char *fmt, ...) {
    if (s->bad) return;
    va_list ap; va_start(ap, fmt); vsnprintf(s->err, sizeof s->err, fmt, ap); va_end(ap); s->bad = kind;
}
static T *mk(St *s, int k, int sort, int n) {
    T *t = calloc(1, sizeof *t); t->k = k; t->sort = sort; t->n = n;
    if (n) t->a = calloc((size_t)n, sizeof *t->a);
    if (s->np == s->cp) { s->cp = s->cp ? 2 * s->cp : 256; s->pool = realloc(s->pool, s->cp * sizeof *s->pool); }
    s->pool[s->np++] = t; return t;
}
static void st_free_terms(St *s) {
    for (size_t i = 0; i < s->np; i++) { free(s->pool[i]->a); free(s->pool[i]->lc); free(s->pool[i]); }
    free(s->pool); s->pool = NULL; s->np = s->cp = 0;
}
static T *num(St *s, DcQ q) { T *t = mk(s, K_NUM, S_RAT, 0); t->q = q; return t; }
static T *bconst(St *s, int b) { T *t = mk(s, K_BOOL, S_BOOL, 0); t->v = b ? 1 : 0; return t; }
static T *symc(St *s, const char *name) { T *t = mk(s, K_SYM, S_SYM, 0); t->s = name; return t; }
static int is_b(const T *t, int b) { return t->k == K_BOOL && t->v == b; }
static DcQ qadd(St *s, DcQ a, DcQ b) { return dc_q_add(a, b, &s->ovf); }
static DcQ qmul(St *s, DcQ a, DcQ b) { return dc_q_mul(a, b, &s->ovf); }
static DcQ qint(St *s, int64_t n) { return dc_q(n, 1, &s->ovf); }

static T *t_not(St *s, T *a) {
    if (a->k == K_BOOL) return bconst(s, !a->v);
    if (a->k == K_NOT) return a->a[0];
    T *t = mk(s, K_NOT, S_BOOL, 1); t->a[0] = a; return t;
}
/* n-ary And (and=1) / Or (and=0) with constant folding */
static T *t_andor(St *s, int and, T **v, int n) {
    int m = 0; T *buf[64]; T **w = n > 64 ? calloc((size_t)n, sizeof *w) : buf;
    for (int i = 0; i < n; i++) {
        if (is_b(v[i], and)) continue;
        if (is_b(v[i], !and)) { if (w != buf) free(w); return bconst(s, !and); }
        w[m++] = v[i];
    }
    T *r;
    if (m == 0) r = bconst(s, and); else if (m == 1) r = w[0];
    else { r = mk(s, and ? K_AND : K_OR, S_BOOL, m); memcpy(r->a, w, (size_t)m * sizeof *w); }
    if (w != buf) free(w);
    return r;
}
static T *t_and2(St *s, T *a, T *b) { T *v[2] = { a, b }; return t_andor(s, 1, v, 2); }
static T *t_or2(St *s, T *a, T *b) { T *v[2] = { a, b }; return t_andor(s, 0, v, 2); }
static T *t_ite(St *s, T *c, T *a, T *b) {
    if (c->k == K_BOOL) return c->v ? a : b;
    if (a == b) return a;
    if (a->sort == S_TUP || b->sort == S_TUP) {
        if (a->sort != S_TUP || b->sort != S_TUP || a->n != b->n) { st_fail(s, 2, "If: branches of different shapes"); return a; }
        T *t = mk(s, K_TUP, S_TUP, a->n);
        for (int i = 0; i < a->n; i++) t->a[i] = t_ite(s, c, a->a[i], b->a[i]);
        return t;
    }
    if (a->sort == S_BOOL) return t_or2(s, t_and2(s, c, a), t_and2(s, t_not(s, c), b));
    T *t = mk(s, K_ITE, a->sort, 3); t->a[0] = c; t->a[1] = a; t->a[2] = b; return t;
}
static T *t_add(St *s, T *a, T *b) {
    if (a->sort != S_RAT || b->sort != S_RAT) { st_fail(s, 2, "Add on a non-rational value"); return a; }
    if (a->k == K_NUM && b->k == K_NUM) return num(s, qadd(s, a->q, b->q));
    if (a->k == K_NUM && dc_q_is_zero(a->q)) return b;
    if (b->k == K_NUM && dc_q_is_zero(b->q)) return a;
    T *t = mk(s, K_ADD, S_RAT, 2); t->a[0] = a; t->a[1] = b; return t;
}
static T *t_mulc(St *s, DcQ c, T *a) {
    if (a->sort != S_RAT) { st_fail(s, 2, "Mul on a non-rational value"); return a; }
    if (a->k == K_NUM) return num(s, qmul(s, c, a->q));
    if (dc_q_is_zero(c)) return num(s, c);
    T *t = mk(s, K_MULC, S_RAT, 1); t->q = c; t->a[0] = a; return t;
}
static T *t_minmax(St *s, int mx, T *a, T *b) {
    if (a->k == K_NUM && b->k == K_NUM) { int c = dc_q_cmp(a->q, b->q); return (mx ? c >= 0 : c <= 0) ? a : b; }
    T *t = mk(s, mx ? K_MAX : K_MIN, S_RAT, 2); t->a[0] = a; t->a[1] = b; return t;
}
static T *t_eq(St *s, T *a, T *b);
static T *t_cmp(St *s, int k, T *a, T *b) {   /* K_LE / K_LT on rationals */
    if (a->sort != S_RAT || b->sort != S_RAT) { st_fail(s, 2, "%s on a non-rational value", k == K_LE ? "Le" : "Lt"); return bconst(s, 0); }
    if (a->k == K_NUM && b->k == K_NUM) { int c = dc_q_cmp(a->q, b->q); return bconst(s, k == K_LE ? c <= 0 : c < 0); }
    T *t = mk(s, k, S_BOOL, 2); t->a[0] = a; t->a[1] = b; return t;
}
static T *t_eq(St *s, T *a, T *b) {
    if (a->sort != b->sort) { st_fail(s, 2, "Eq between values of different sorts"); return bconst(s, 0); }
    if (a->sort == S_TUP) {
        if (a->n != b->n) { st_fail(s, 2, "Eq between tuples of different arity"); return bconst(s, 0); }
        T *v[64]; if (a->n > 64) { st_fail(s, 1, "tuple wider than 64"); return bconst(s, 0); }
        for (int i = 0; i < a->n; i++) v[i] = t_eq(s, a->a[i], b->a[i]);
        return t_andor(s, 1, v, a->n);
    }
    if (a->sort == S_BOOL) return t_or2(s, t_and2(s, a, b), t_and2(s, t_not(s, a), t_not(s, b)));
    if (a->sort == S_SYM && a->k == K_SYM && b->k == K_SYM) return bconst(s, !strcmp(a->s, b->s));
    if (a->sort == S_SYM && a->k == K_SV && b->k == K_SV && a->v == b->v) return bconst(s, 1);
    if (a->sort == S_RAT && a->k == K_NUM && b->k == K_NUM) return bconst(s, dc_q_cmp(a->q, b->q) == 0);
    T *t = mk(s, K_EQ, S_BOOL, 2); t->a[0] = a; t->a[1] = b; return t;
}

/* ---------- the module: declarations, carriers, maps ---------- */
static const Sx *module_named(St *s, const char *mn) {
    for (size_t i = 0; s->all && i < s->all->n; i++) { const Sx *f = s->all->items[i];
        if (sx_head_is(f, "DC.Module") && f->n >= 2 && sx_is_sym(f->items[1], mn)) return f; }
    return NULL;
}
/* a name as module m sees it: its own declaration first, then (Import M (Only ..)) or (Import M);
 * an imported declaration's own names resolve in its module (docs/IMPORT-SCOPE.md) */
static const Sx *decl_in(St *s, const Sx *m, const char *head, const char *name, int depth) {
    if (!m || depth > 8) return NULL;
    for (size_t i = 2; i < m->n; i++) { const Sx *d = m->items[i];
        if (d->kind == SX_LIST && d->n >= 2 && !sx_head_is(d, "Import") && (!head || sx_head_is(d, head)) && sx_is_sym(d->items[1], name)) return d; }
    for (size_t i = 2; i < m->n; i++) { const Sx *d = m->items[i];
        if (!sx_head_is(d, "Import") || d->n < 2 || d->items[1]->kind != SX_SYM) continue;
        const Sx *only = sx_find(d, "Only", 2);
        if (only) { int f = 0; for (size_t j = 1; j < only->n; j++) if (sx_is_sym(only->items[j], name)) f = 1; if (!f) continue; }
        const Sx *r = decl_in(s, module_named(s, d->items[1]->text), head, name, depth + 1);
        if (r) return r; }
    return NULL;
}
static const Sx *decl(St *s, const char *head, const char *name) { return decl_in(s, s->cur, head, name, 0); }
static const Sx *modof(St *s, const Sx *d) {   /* the module that declares d */
    for (size_t i = 0; s->all && i < s->all->n; i++) { const Sx *f = s->all->items[i];
        if (!sx_head_is(f, "DC.Module")) continue;
        for (size_t k = 2; k < f->n; k++) if (f->items[k] == d) return f; }
    return s->cur;
}
static const Sx *fld(const Sx *d, const char *f) { return d ? sx_find(d, f, 2) : NULL; }
static const char *fsym(const Sx *d, const char *f) { const Sx *x = fld(d, f); return x && x->n >= 2 && x->items[1]->kind == SX_SYM ? x->items[1]->text : NULL; }

typedef struct Env { int n; const char *nm[48]; T *val[48]; } Env;
static void bind(St *s, Env *e, const char *nm, T *v) {
    if (e->n >= 48) { st_fail(s, 1, "more than 48 bound variables"); return; }
    e->nm[e->n] = nm; e->val[e->n++] = v;
}
static T *look(const Env *e, const char *nm) { for (int i = e->n - 1; i >= 0; i--) if (!strcmp(e->nm[i], nm)) return e->val[i]; return NULL; }

static T *eval(St *s, const Sx *x, const Env *e);
static T *apply(St *s, const Sx *md, T **args, int n);

static T *lit(St *s, const Sx *x) {   /* a literal symbol: number, Bool or symbol constant */
    if (sx_is_sym(x, "True")) return bconst(s, 1);
    if (sx_is_sym(x, "False")) return bconst(s, 0);
    DcQ q; if (x->kind == SX_SYM && (x->text[0] == '-' || (x->text[0] >= '0' && x->text[0] <= '9')) && dc_q_parse(x->text, &q) == 0) return num(s, q);
    return symc(s, x->text);
}
static T *match(St *s, const Sx *p, T *a, Env *e) {   /* the condition under which pattern p matches a; binds its variables */
    if (p->kind == SX_SYM && p->text[0] == '$') { bind(s, e, p->text, a); return bconst(s, 1); }
    if (sx_is_sym(p, "_")) return bconst(s, 1);
    if (p->kind == SX_SYM) { T *l = lit(s, p); return l->sort == a->sort ? t_eq(s, a, l) : bconst(s, 0); }
    if (sx_head_is(p, "Tuple")) {
        if (a->k != K_TUP || a->n != (int)p->n - 1) { st_fail(s, 2, "Cases: a Tuple pattern of arity %zu against a value of another shape", p->n - 1); return bconst(s, 0); }
        T *c = bconst(s, 1);
        for (int i = 0; i < a->n; i++) c = t_and2(s, c, match(s, p->items[i + 1], a->a[i], e));
        return c;
    }
    char *ps = sx_print(p); st_fail(s, 1, "Cases pattern %.60s is outside the CheckStatistic fragment (variable, literal or Tuple)", ps); free(ps);
    return bconst(s, 0);
}
static T *apply_in(St *s, const Sx *md, T **args, int n);
static T *apply(St *s, const Sx *md, T **args, int n) {
    const Sx *sv = s->cur; s->cur = modof(s, md); T *r = apply_in(s, md, args, n); s->cur = sv; return r;
}
static T *apply_in(St *s, const Sx *md, T **args, int n) {
    const char *mn = md->items[1]->text;
    const Sx *ps = fld(md, "Parameters"); int np = ps ? (int)ps->n - 1 : 0;
    if (n != np + 1) { st_fail(s, 2, "map %s applied to %d arguments; it takes %d parameters and the argument", mn, n, np); return bconst(s, 0); }
    Env e = { 0 };
    for (int i = 0; i < np; i++) { const Sx *pv = ps->items[i + 1];
        const Sx *v = pv->kind == SX_LIST && pv->n >= 1 ? pv->items[0] : pv;
        if (v->kind != SX_SYM) { st_fail(s, 2, "map %s: a parameter must be ($v C)", mn); return bconst(s, 0); }
        bind(s, &e, v->text, args[i]); }
    T *arg = args[np];
    const Sx *bd = fld(md, "Body");
    if (bd) {
        if (bd->n != 3 || bd->items[1]->kind != SX_LIST || bd->items[1]->n != 1) { st_fail(s, 2, "map %s: expected (Body ($x) expr)", mn); return bconst(s, 0); }
        bind(s, &e, bd->items[1]->items[0]->text, arg);
        return eval(s, bd->items[2], &e);
    }
    const Sx *cs = fld(md, "Cases");
    if (!cs) { st_fail(s, 1, "map %s is neither a Body nor a Cases map (CheckStatistic fragment)", mn); return bconst(s, 0); }
    int last = -1; T *conds[64]; Env envs[64];
    if (cs->n - 1 > 64) { st_fail(s, 1, "map %s: more than 64 Cases", mn); return bconst(s, 0); }
    for (size_t i = 1; i < cs->n && last < 0; i++) {
        const Sx *c = cs->items[i];
        if (c->kind != SX_LIST || c->n != 2) { st_fail(s, 2, "map %s: a case must be (pattern expr)", mn); return bconst(s, 0); }
        envs[i - 1] = e; conds[i - 1] = match(s, c->items[0], arg, &envs[i - 1]);
        if (is_b(conds[i - 1], 1)) last = (int)i - 1;
    }
    if (s->bad) return bconst(s, 0);
    if (last < 0) { st_fail(s, 1, "map %s: its Cases are not exhaustive by pattern on this argument", mn); return bconst(s, 0); }
    T *r = eval(s, cs->items[last + 1]->items[1], &envs[last]);
    for (int i = last - 1; i >= 0; i--) if (!is_b(conds[i], 0)) r = t_ite(s, conds[i], eval(s, cs->items[i + 1]->items[1], &envs[i]), r);
    return r;
}
static T *eval(St *s, const Sx *x, const Env *e) {
    if (s->bad) return bconst(s, 0);
    if (x->kind == SX_SYM) {
        if (x->text[0] == '$') { T *v = look(e, x->text); if (!v) st_fail(s, 2, "unbound variable %s", x->text); return v ? v : bconst(s, 0); }
        return lit(s, x);
    }
    if (x->kind != SX_LIST || x->n == 0 || x->items[0]->kind != SX_SYM) { st_fail(s, 1, "a string or empty term is outside the CheckStatistic fragment"); return bconst(s, 0); }
    const char *h = x->items[0]->text; int n = (int)x->n - 1;
    if (!strcmp(h, "Rat") && n == 2) { DcQ p, q;
        if (dc_q_parse(x->items[1]->text, &p) || dc_q_parse(x->items[2]->text, &q) || dc_q_is_zero(q)) { st_fail(s, 2, "(Rat p q) needs integer p and nonzero q"); return bconst(s, 0); }
        return num(s, dc_q_div(p, q, &s->ovf)); }
    if (!strcmp(h, "Switch") && n >= 2) {   /* T-LS-MOTIVATION (beyond release): (Switch key (symbol expr) .. [(Any expr)]), total and
                                               exclusive as families.c reads it; a symbolic key over an enumerated carrier becomes an If chain */
        T *k = eval(s, x->items[1], e); if (s->bad) return bconst(s, 0);
        if (k->sort != S_SYM) { st_fail(s, 2, "Switch on a value that is not a symbol"); return bconst(s, 0); }
        const Sx *any = NULL;
        for (int i = 2; i <= n; i++) { const Sx *a = x->items[i];
            if (a->kind != SX_LIST || a->n != 2 || a->items[0]->kind != SX_SYM) { st_fail(s, 2, "a Switch arm must be (symbol expr)"); return bconst(s, 0); }
            for (int j = 2; j < i; j++) if (!strcmp(x->items[j]->items[0]->text, a->items[0]->text)) { st_fail(s, 2, "Switch is not exclusive: two arms for %s", a->items[0]->text); return bconst(s, 0); }
            if (!strcmp(a->items[0]->text, "Any")) any = a; }
        if (k->k == K_SYM) {
            for (int i = 2; i <= n; i++) if (!strcmp(x->items[i]->items[0]->text, k->s)) return eval(s, x->items[i]->items[1], e);
            if (any) return eval(s, any->items[1], e);
            st_fail(s, 2, "Switch has no arm for %s and no Any arm", k->s); return bconst(s, 0); }
        if (k->k != K_SV) { st_fail(s, 1, "Switch on a symbolic term other than a variable is outside the fragment"); return bconst(s, 0); }
        const Sx *dom = s->bvdom[k->v]; T *r = NULL;
        for (int d = (int)dom->n - 1; d >= 1; d--) {   /* one arm per value of the key's carrier */
            const char *val = dom->items[d]->text; const Sx *arm = any;
            for (int i = 2; i <= n; i++) if (!strcmp(x->items[i]->items[0]->text, val)) arm = x->items[i];
            if (!arm) { st_fail(s, 2, "Switch has no arm for %s and no Any arm", val); return bconst(s, 0); }
            T *b = eval(s, arm->items[1], e); if (s->bad) return bconst(s, 0);
            r = r ? t_ite(s, t_eq(s, k, symc(s, val)), b, r) : b; }
        return r ? r : bconst(s, 0); }
    if (!strcmp(h, "GetTuple") && n == 2) {   /* T-LS-MOTIVATION (beyond release): tuple projection by a literal index */
        DcQ q; T *t = eval(s, x->items[1], e); if (s->bad) return bconst(s, 0);
        if (x->items[2]->kind != SX_SYM || dc_q_parse(x->items[2]->text, &q) || q.b || q.d != 1 || q.n < 0) { st_fail(s, 2, "GetTuple needs a literal index"); return bconst(s, 0); }
        long ix = (long)q.n;
        if (t->k != K_TUP || ix >= t->n) { st_fail(s, 2, "GetTuple on a value that is not a tuple of that width"); return bconst(s, 0); }
        return t->a[ix]; }
    T *v[64]; if (n > 64) { st_fail(s, 1, "a term with more than 64 arguments"); return bconst(s, 0); }
    for (int i = 0; i < n; i++) { v[i] = eval(s, x->items[i + 1], e); if (s->bad) return bconst(s, 0); }
    if (!strcmp(h, "Tuple")) { T *t = mk(s, K_TUP, S_TUP, n); memcpy(t->a, v, (size_t)n * sizeof *v); return t; }
    if (!strcmp(h, "And") || !strcmp(h, "Or")) {
        for (int i = 0; i < n; i++) if (v[i]->sort != S_BOOL) { st_fail(s, 2, "%s on a non-Bool value", h); return bconst(s, 0); }
        return t_andor(s, h[0] == 'A', v, n); }
    if (!strcmp(h, "Not") && n == 1) { if (v[0]->sort != S_BOOL) { st_fail(s, 2, "Not on a non-Bool value"); return bconst(s, 0); } return t_not(s, v[0]); }
    if (!strcmp(h, "If") && n == 3) { if (v[0]->sort != S_BOOL) { st_fail(s, 2, "If on a non-Bool condition"); return bconst(s, 0); } return t_ite(s, v[0], v[1], v[2]); }
    if (!strcmp(h, "Add") && n >= 1) { T *r = v[0]; for (int i = 1; i < n; i++) r = t_add(s, r, v[i]); return r; }
    if (!strcmp(h, "Sub") && n == 2) return t_add(s, v[0], t_mulc(s, qint(s, -1), v[1]));
    if (!strcmp(h, "Sub") && n == 1) return t_mulc(s, qint(s, -1), v[0]);
    if (!strcmp(h, "Mul") && n == 2) {
        if (v[0]->k == K_NUM) return t_mulc(s, v[0]->q, v[1]);
        if (v[1]->k == K_NUM) return t_mulc(s, v[1]->q, v[0]);
        st_fail(s, 1, "Mul of two non-constant terms is nonlinear (outside the CheckStatistic fragment)"); return bconst(s, 0); }
    if (!strcmp(h, "Div") && n == 2) {
        if (v[1]->k != K_NUM || dc_q_is_zero(v[1]->q)) { st_fail(s, 1, "Div by a non-constant or zero term is outside the CheckStatistic fragment"); return bconst(s, 0); }
        return t_mulc(s, dc_q_div(qint(s, 1), v[1]->q, &s->ovf), v[0]); }
    if ((!strcmp(h, "Min") || !strcmp(h, "Max")) && n >= 1) {
        T *r = v[0]; for (int i = 1; i < n; i++) {
            if (r->sort != S_RAT || v[i]->sort != S_RAT) { st_fail(s, 2, "%s on a non-rational value", h); return bconst(s, 0); }
            r = t_minmax(s, h[1] == 'a', r, v[i]); }
        return r; }
    if (!strcmp(h, "Le") && n == 2) return t_cmp(s, K_LE, v[0], v[1]);
    if (!strcmp(h, "Lt") && n == 2) return t_cmp(s, K_LT, v[0], v[1]);
    if (!strcmp(h, "Ge") && n == 2) return t_cmp(s, K_LE, v[1], v[0]);
    if (!strcmp(h, "Gt") && n == 2) return t_cmp(s, K_LT, v[1], v[0]);
    if (!strcmp(h, "Eq") && n == 2) return t_eq(s, v[0], v[1]);
    if ((!strcmp(h, "First") || !strcmp(h, "Second")) && n == 1) {
        int i = h[0] == 'F' ? 0 : 1;
        if (v[0]->k != K_TUP || v[0]->n <= i) { st_fail(s, 2, "%s on a value that is not a tuple", h); return bconst(s, 0); }
        return v[0]->a[i]; }
    const Sx *md = decl(s, "Map", h);
    if (md) return apply(s, md, v, n);
    st_fail(s, 1, "operator %s is outside the CheckStatistic fragment", h); return bconst(s, 0);
}

/* ---------- carriers: membership and fresh variables ---------- */
static int builtin_type(const char *n) { return !strcmp(n, "Rational") || !strcmp(n, "Bool") || !strcmp(n, "Symbol"); }
static const Sx *cspec(const Sx *cd) {
    for (size_t i = 2; i < cd->n; i++) { const Sx *f = cd->items[i];
        if (sx_head_is(f, "All") || sx_head_is(f, "Enum") || sx_head_is(f, "Subset") || sx_head_is(f, "Product")) return f; }
    return NULL;
}
static T *member_in(St *s, const char *cn, T *t);
static T *member(St *s, const char *cn, T *t) {
    if (builtin_type(cn)) return bconst(s, 1);
    const Sx *cd = decl(s, "Carrier", cn); if (!cd) return member_in(s, cn, t);
    const Sx *sv = s->cur; s->cur = modof(s, cd); T *r = member_in(s, cn, t); s->cur = sv; return r;
}
static T *member_in(St *s, const char *cn, T *t) {
    const Sx *cd = decl(s, "Carrier", cn), *sp = cd ? cspec(cd) : NULL;
    if (!cd || !sp) { st_fail(s, cd ? 1 : 2, cd ? "carrier %s: its form is outside the CheckStatistic fragment" : "unknown carrier %s", cn); return bconst(s, 0); }
    if (sx_head_is(sp, "All")) return bconst(s, 1);
    if (sx_head_is(sp, "Enum")) {
        T *r = bconst(s, 0);
        for (size_t i = 1; i < sp->n; i++) { T *l = lit(s, sp->items[i]); if (l->sort == t->sort) r = t_or2(s, r, t_eq(s, t, l)); }
        return r; }
    if (sx_head_is(sp, "Subset") && sp->n == 3 && sp->items[1]->kind == SX_SYM && sp->items[2]->kind == SX_SYM) {
        const Sx *pm = decl(s, "Map", sp->items[2]->text);
        if (!pm) { st_fail(s, 2, "carrier %s: unknown predicate %s", cn, sp->items[2]->text); return bconst(s, 0); }
        T *a[1] = { t };
        return t_and2(s, member(s, sp->items[1]->text, t), apply(s, pm, a, 1)); }
    if (sx_head_is(sp, "Product")) {
        if (t->k != K_TUP || t->n != (int)sp->n - 1) { st_fail(s, 2, "carrier %s: a Product against a value of another shape", cn); return bconst(s, 0); }
        T *r = bconst(s, 1);
        for (int i = 0; i < t->n; i++) r = t_and2(s, r, member(s, sp->items[i + 1]->text, t->a[i]));
        return r; }
    st_fail(s, 1, "carrier %s: its form is outside the CheckStatistic fragment", cn); return bconst(s, 0);
}
static T *var(St *s, int kind, const char *label, const Sx *dom) {
    T *t;
    if (kind == K_RV) {
        if (s->nrv >= ST_MAXV) { st_fail(s, 1, "more than %d rational variables in one obligation", ST_MAXV); return bconst(s, 0); }
        t = mk(s, K_RV, S_RAT, 0); t->v = s->nrv; snprintf(s->rvname[s->nrv++], 48, "%s", label);
    } else {
        if (s->nbv >= ST_MAXB) { st_fail(s, 1, "more than %d Bool/symbol variables in one obligation", ST_MAXB); return bconst(s, 0); }
        t = mk(s, kind, kind == K_BV ? S_BOOL : S_SYM, 0); t->v = s->nbv;
        s->bvsym[s->nbv] = kind == K_SV; s->bvdom[s->nbv] = dom; snprintf(s->bvname[s->nbv++], 48, "%s", label);
    }
    return t;
}
static const Sx *enum_of(St *s, const char *cn) {
    const Sx *cd = decl(s, "Carrier", cn), *sp = cd ? cspec(cd) : NULL;
    if (!sp) return NULL;
    if (sx_head_is(sp, "Enum")) return sp;
    const Sx *r = NULL, *sv = s->cur; s->cur = modof(s, cd);
    if (sx_head_is(sp, "Subset") && sp->n == 3 && sp->items[1]->kind == SX_SYM) r = enum_of(s, sp->items[1]->text);
    s->cur = sv; return r;
}
static T *fresh_type(St *s, const Sx *ty, const char *label);
static T *fresh_in(St *s, const char *cn, const char *label);
static T *fresh(St *s, const char *cn, const char *label) {
    if (builtin_type(cn)) { Sx tmp = { .kind = SX_SYM, .text = (char *)cn }; return fresh_type(s, &tmp, label); }
    const Sx *cd = decl(s, "Carrier", cn); if (!cd) return fresh_in(s, cn, label);
    const Sx *sv = s->cur; s->cur = modof(s, cd); T *r = fresh_in(s, cn, label); s->cur = sv; return r;
}
static T *fresh_in(St *s, const char *cn, const char *label) {
    const Sx *cd = decl(s, "Carrier", cn), *sp = cd ? cspec(cd) : NULL, *of = fld(cd, "Of");
    if (!cd || !of || of->n != 2) { st_fail(s, 2, "unknown carrier %s", cn); return bconst(s, 0); }
    if (sp && sx_head_is(sp, "Product")) {
        T *t = mk(s, K_TUP, S_TUP, (int)sp->n - 1); char lb[48];
        for (int i = 0; i < t->n; i++) { snprintf(lb, sizeof lb, "%s.%d", label, i + 1); t->a[i] = fresh(s, sp->items[i + 1]->text, lb); }
        return t; }
    const Sx *ty = of->items[1];
    if (ty->kind == SX_SYM && !strcmp(ty->text, "Symbol")) {
        const Sx *en = enum_of(s, cn);
        if (!en) { st_fail(s, 1, "a Symbol variable over carrier %s, which is not enumerated, is outside the CheckStatistic fragment", cn); return bconst(s, 0); }
        return var(s, K_SV, label, en); }
    if (sp && sx_head_is(sp, "Subset") && sp->n == 3 && sp->items[1]->kind == SX_SYM) return fresh(s, sp->items[1]->text, label);
    return fresh_type(s, ty, label);
}
static T *fresh_type(St *s, const Sx *ty, const char *label) {
    if (sx_is_sym(ty, "Rational")) return var(s, K_RV, label, NULL);
    if (sx_is_sym(ty, "Bool")) return var(s, K_BV, label, NULL);
    if (ty->kind == SX_SYM && !builtin_type(ty->text)) return fresh(s, ty->text, label);
    if (sx_head_is(ty, "Tuple")) {
        T *t = mk(s, K_TUP, S_TUP, (int)ty->n - 1); char lb[48];
        for (int i = 0; i < t->n; i++) { snprintf(lb, sizeof lb, "%s.%d", label, i + 1); t->a[i] = fresh_type(s, ty->items[i + 1], lb); }
        return t; }
    char *ts = sx_print(ty); st_fail(s, 1, "a variable of type %.60s is outside the CheckStatistic fragment", ts); free(ts);
    return bconst(s, 0);
}

/* ---------- substitution (also the witness replay) ---------- */
static T *subst(St *s, T *t, const int *bv, const DcQ *rv) {
    switch (t->k) {
    case K_NUM: case K_BOOL: case K_SYM: case K_LIN: return t;
    case K_RV: return rv ? num(s, rv[t->v]) : t;
    case K_BV: return bv ? bconst(s, bv[t->v]) : t;
    case K_SV: return bv ? symc(s, s->bvdom[t->v]->items[1 + bv[t->v]]->text) : t;
    default: break;
    }
    T *v[64]; for (int i = 0; i < t->n; i++) v[i] = subst(s, t->a[i], bv, rv);
    switch (t->k) {
    case K_ADD: return t_add(s, v[0], v[1]);
    case K_MULC: return t_mulc(s, t->q, v[0]);
    case K_MIN: return t_minmax(s, 0, v[0], v[1]);
    case K_MAX: return t_minmax(s, 1, v[0], v[1]);
    case K_ITE: return t_ite(s, v[0], v[1], v[2]);
    case K_LE: case K_LT: return t_cmp(s, t->k, v[0], v[1]);
    case K_EQ: return t_eq(s, v[0], v[1]);
    case K_AND: case K_OR: return t_andor(s, t->k == K_AND, v, t->n);
    case K_NOT: return t_not(s, v[0]);
    case K_TUP: { T *r = mk(s, K_TUP, S_TUP, t->n); memcpy(r->a, v, (size_t)t->n * sizeof *v); return r; }
    }
    return t;
}

/* ---------- linear terms ---------- */
/* c.x + k for a term free of If (Min/Max are rewritten to If first); 0 if t is not such a term */
static int linof(St *s, const T *t, DcQ *c, DcQ *k) {
    switch (t->k) {
    case K_NUM: for (int i = 0; i < ST_MAXV; i++) c[i] = qint(s, 0); *k = t->q; return 1;
    case K_RV: for (int i = 0; i < ST_MAXV; i++) c[i] = qint(s, 0); c[t->v] = qint(s, 1); *k = qint(s, 0); return 1;
    case K_MULC: if (!linof(s, t->a[0], c, k)) return 0;
        for (int i = 0; i < ST_MAXV; i++) { c[i] = qmul(s, t->q, c[i]); }
        *k = qmul(s, t->q, *k); return 1;
    case K_ADD: { DcQ c2[ST_MAXV], k2; if (!linof(s, t->a[0], c, k) || !linof(s, t->a[1], c2, &k2)) return 0;
        for (int i = 0; i < ST_MAXV; i++) { c[i] = qadd(s, c[i], c2[i]); }
        *k = qadd(s, *k, k2); return 1; }
    default: return 0;
    }
}
static T *no_minmax(St *s, T *t) {   /* Min a b = If (Le a b) a b; Max a b = If (Le a b) b a */
    if (!t->n) return t;
    T *v[64]; if (t->n > 64) { st_fail(s, 1, "a term with more than 64 operands"); return t; }
    int ch = 0; for (int i = 0; i < t->n; i++) { v[i] = no_minmax(s, t->a[i]); if (v[i] != t->a[i]) ch = 1; }
    if (t->k == K_MIN || t->k == K_MAX) { T *c = t_cmp(s, K_LE, v[0], v[1]); return t->k == K_MIN ? t_ite(s, c, v[0], v[1]) : t_ite(s, c, v[1], v[0]); }
    if (!ch) return t;
    switch (t->k) {
    case K_ADD: return t_add(s, v[0], v[1]);
    case K_MULC: return t_mulc(s, t->q, v[0]);
    case K_ITE: return t_ite(s, v[0], v[1], v[2]);
    case K_LE: case K_LT: return t_cmp(s, t->k, v[0], v[1]);
    case K_EQ: return t_eq(s, v[0], v[1]);
    case K_AND: case K_OR: return t_andor(s, t->k == K_AND, v, t->n);
    case K_NOT: return t_not(s, v[0]);
    default: { T *r = mk(s, t->k, t->sort, t->n); r->q = t->q; r->v = t->v; r->s = t->s; memcpy(r->a, v, (size_t)t->n * sizeof *v); return r; }
    }
}
static int ite_free(const T *t) { if (t->k == K_ITE) return 0; for (int i = 0; i < t->n; i++) if (!ite_free(t->a[i])) return 0; return 1; }
/* a comparison whose operands are free of If; one exists in every non-constant formula, since the
 * innermost If's condition is built from such comparisons */
static T *find_atom(T *t) {
    if (t->k == K_LE || t->k == K_LT || t->k == K_EQ) {
        if (t->a[0]->sort == S_RAT && ite_free(t->a[0]) && ite_free(t->a[1])) return t; }
    for (int i = 0; i < t->n; i++) { T *r = find_atom(t->a[i]); if (r) return r; }
    return NULL;
}
static int teq(const T *a, const T *b) {
    if (a == b) return 1;
    if (a->k != b->k || a->n != b->n || a->v != b->v) return 0;
    if ((a->k == K_NUM || a->k == K_MULC) && dc_q_cmp(a->q, b->q)) return 0;
    if (a->k == K_SYM && strcmp(a->s, b->s)) return 0;
    for (int i = 0; i < a->n; i++) if (!teq(a->a[i], b->a[i])) return 0;
    return 1;
}
static T *assign(St *s, T *t, const T *atom, int val) {   /* t with every copy of atom replaced by val */
    if ((t->k == K_LE || t->k == K_LT || t->k == K_EQ) && teq(t, atom)) return bconst(s, val);
    if (!t->n || (t->sort == S_RAT && ite_free(t))) return t;
    T *v[64]; int ch = 0;
    for (int i = 0; i < t->n; i++) { v[i] = assign(s, t->a[i], atom, val); if (v[i] != t->a[i]) ch = 1; }
    if (!ch) return t;
    switch (t->k) {
    case K_ADD: return t_add(s, v[0], v[1]);
    case K_MULC: return t_mulc(s, t->q, v[0]);
    case K_ITE: return t_ite(s, v[0], v[1], v[2]);
    case K_LE: case K_LT: return t_cmp(s, t->k, v[0], v[1]);
    case K_EQ: return t_eq(s, v[0], v[1]);
    case K_AND: case K_OR: return t_andor(s, t->k == K_AND, v, t->n);
    case K_NOT: return t_not(s, v[0]);
    default: { T *r = mk(s, t->k, t->sort, t->n); r->q = t->q; r->v = t->v; r->s = t->s; memcpy(r->a, v, (size_t)t->n * sizeof *v); return r; }
    }
}
static void pool_release(St *s, size_t mark) {
    for (size_t i = mark; i < s->np; i++) { free(s->pool[i]->a); free(s->pool[i]->lc); free(s->pool[i]); }
    s->np = mark;
}

/* ---------- Fourier-Motzkin over exact rationals, with a model ---------- */
typedef struct { DcQ c[ST_MAXV]; DcQ k; int strict; } Con;   /* sum c_i x_i + k (< or <=) 0 */
static int con_trivial(const Con *c, int nv) { for (int i = 0; i < nv; i++) if (!dc_q_is_zero(c->c[i])) return 0; return 1; }
static int con_holds_const(const Con *c) { int sg = dc_q_sign(c->k); return c->strict ? sg < 0 : sg <= 0; }
static int fm(St *s, const Con *in, int n, int nv, DcQ *model) {   /* 1 feasible (model set), 0 infeasible, -1 limit */
    Con *st[ST_MAXV + 1]; int sn[ST_MAXV + 1]; int rc = 1;
    st[0] = malloc((size_t)(n ? n : 1) * sizeof(Con)); memcpy(st[0], in, (size_t)n * sizeof(Con)); sn[0] = n;
    int j;
    for (j = 0; j < nv; j++) {
        const Con *a = st[j]; int an = sn[j], np = 0, nn = 0, nz = 0;
        for (int i = 0; i < an; i++) { int sg = dc_q_sign(a[i].c[j]); if (sg > 0) np++; else if (sg < 0) nn++; else nz++; }
        long tot = (long)nz + (long)np * nn;
        if (tot > ST_FM_CAP) { rc = -1; break; }
        Con *b = malloc((size_t)(tot ? tot : 1) * sizeof(Con)); int bn = 0;
        for (int i = 0; i < an; i++) if (dc_q_is_zero(a[i].c[j])) {
            if (con_trivial(&a[i], nv)) { if (!con_holds_const(&a[i])) { rc = 0; } continue; }
            b[bn++] = a[i]; }
        for (int p = 0; p < an && rc == 1; p++) if (dc_q_sign(a[p].c[j]) > 0)
            for (int q = 0; q < an; q++) if (dc_q_sign(a[q].c[j]) < 0) {
                DcQ mp = dc_q_abs(a[q].c[j]), mq = a[p].c[j]; Con c;   /* mp*P + mq*Q eliminates x_j */
                for (int i = 0; i < ST_MAXV; i++) c.c[i] = qadd(s, qmul(s, mp, a[p].c[i]), qmul(s, mq, a[q].c[i]));
                c.c[j] = qint(s, 0);
                c.k = qadd(s, qmul(s, mp, a[p].k), qmul(s, mq, a[q].k)); c.strict = a[p].strict || a[q].strict;
                if (con_trivial(&c, nv)) { if (!con_holds_const(&c)) rc = 0; continue; }
                b[bn++] = c; }
        st[j + 1] = b; sn[j + 1] = bn;
        if (rc != 1 || s->ovf) { j++; break; }
    }
    if (rc == 1 && !s->ovf) {
        for (int i = 0; i < sn[nv]; i++) if (!con_holds_const(&st[nv][i])) rc = 0;
    }
    if (rc == 1 && !s->ovf) {   /* back-substitution: x_{nv-1} first, from the stage where it is the first live variable */
        for (int v = 0; v < ST_MAXV; v++) model[v] = qint(s, 0);
        for (int v = nv - 1; v >= 0; v--) {
            int hl = 0, hu = 0, sl = 0, su = 0; DcQ L = qint(s, 0), U = qint(s, 0);
            for (int i = 0; i < sn[v]; i++) { const Con *c = &st[v][i]; int sg = dc_q_sign(c->c[v]); if (!sg) continue;
                DcQ rest = c->k;
                for (int w = v + 1; w < nv; w++) rest = qadd(s, rest, qmul(s, c->c[w], model[w]));
                DcQ bnd = dc_q_div(dc_q_sub(qint(s, 0), rest, &s->ovf), c->c[v], &s->ovf);   /* x_v (<=,<) bnd if sg>0, (>=,>) if sg<0 */
                if (sg > 0) { int cm = hu ? dc_q_cmp(bnd, U) : -1; if (cm < 0 || (cm == 0 && c->strict)) { if (cm < 0) su = 0; U = bnd; su |= c->strict; } hu = 1; }
                else { int cm = hl ? dc_q_cmp(bnd, L) : 1; if (cm > 0 || (cm == 0 && c->strict)) { if (cm > 0) sl = 0; L = bnd; sl |= c->strict; } hl = 1; } }
            DcQ x;
            if (hl && hu) x = dc_q_cmp(L, U) == 0 ? L : dc_q_div(qadd(s, L, U), qint(s, 2), &s->ovf);
            else if (hl) x = sl ? qadd(s, L, qint(s, 1)) : L;
            else if (hu) x = su ? qadd(s, U, qint(s, -1)) : U;
            else x = qint(s, 0);
            model[v] = x;
        }
    }
    for (int i = 0; i < j + 1 && i <= nv; i++) free(st[i]);
    if (s->ovf) { st_fail(s, 3, "exact arithmetic memory limit in the decision procedure"); return -1; }
    return rc;
}


/* T-LS-MOTIVATION (beyond release; used only through ops_lra.h, so step 13/15 answers are unchanged):
 * the same exact Fourier-Motzkin, with three standard reductions that change no answer, only the work:
 *  (1) an equality (two opposite non-strict rows) is solved for one variable and substituted (Gaussian step);
 *  (2) each stage eliminates the variable with the fewest new rows (np*nn - np - nn), not index order;
 *  (3) rows are scaled so their first nonzero coefficient is +-1, and of rows with equal coefficients only the
 *      tightest is kept.  The model is rebuilt in reverse order: FM stages by bounds, equalities by solving. */
static int con_cmpc(const void *a, const void *b) {
    const Con *x = a, *y = b;
    for (int i = 0; i < ST_MAXV; i++) { int c = dc_q_cmp(x->c[i], y->c[i]); if (c) return c; }
    int c = dc_q_cmp(y->k, x->k); if (c) return c;   /* tighter (larger k) first */
    return y->strict - x->strict;                      /* strict first */
}
static int fm2_norm(St *s, Con *a, int n, int nv) {   /* scale and dedupe in place; -1 infeasible constant row; else new n */
    int m = 0;
    for (int i = 0; i < n; i++) { Con *c = &a[i]; int f = -1;
        for (int v = 0; v < nv && f < 0; v++) if (!dc_q_is_zero(c->c[v])) f = v;
        if (f < 0) { if (!con_holds_const(c)) return -1; continue; }
        DcQ sc = dc_q_abs(c->c[f]);
        if (dc_q_cmp(sc, qint(s, 1))) { DcQ inv = dc_q_div(qint(s, 1), sc, &s->ovf);
            for (int v = 0; v < nv; v++) c->c[v] = qmul(s, inv, c->c[v]);
            c->k = qmul(s, inv, c->k); }
        a[m++] = *c; }
    if (m > 1) qsort(a, (size_t)m, sizeof *a, con_cmpc);
    int w = 0;
    for (int i = 0; i < m; i++) { if (w) { int same = 1; for (int v = 0; v < nv && same; v++) same = !dc_q_cmp(a[i].c[v], a[w - 1].c[v]); if (same) continue; }
        a[w++] = a[i]; }
    return w;
}
static int fm2(St *s, const Con *in, int n, int nv, DcQ *model) {   /* 1 feasible (model set), 0 infeasible, -1 limit */
    int cap = n + 1; Con *a = malloc((size_t)cap * sizeof *a); if (!a) return -1;
    memcpy(a, in, (size_t)n * sizeof *a);
    for (int i = n; i < cap; i++) memset(&a[i], 0, sizeof a[i]);
    for (int i = 0; i < n; i++) for (int v = nv; v < ST_MAXV; v++) a[i].c[v] = qint(s, 0);
    typedef struct { int kind, var; Con *rows; int nr; Con eq; } Stage;   /* kind 0: FM on var (rows before); 1: equality eq solved for var */
    Stage *sg = calloc((size_t)nv + 1, sizeof *sg); int ns = 0, rc = 1, done[ST_MAXV] = { 0 };
    n = fm2_norm(s, a, n, nv); if (n < 0) rc = 0;
    for (int left = nv; rc == 1 && left > 0 && !s->ovf; left--) {
        int ev = -1, ei = -1;   /* (1) an equality: rows i, j with c_j = -c_i, k_j = -k_i, both non-strict */
        for (int i = 0; i < n && ei < 0; i++) { if (a[i].strict) continue;
            for (int j = i + 1; j < n && ei < 0; j++) { if (a[j].strict || dc_q_cmp(a[j].k, dc_q_sub(qint(s, 0), a[i].k, &s->ovf))) continue;
                int opp = 1; for (int v = 0; v < nv && opp; v++) opp = !dc_q_cmp(a[j].c[v], dc_q_sub(qint(s, 0), a[i].c[v], &s->ovf));
                if (opp) ei = i; } }
        if (ei >= 0) { for (int v = 0; v < nv && ev < 0; v++) if (!done[v] && !dc_q_is_zero(a[ei].c[v])) ev = v; }
        if (ev >= 0) {   /* x_ev = -(k + sum_{w != ev} c_w x_w) / c_ev, substituted into every row */
            Con e = a[ei]; DcQ ce = e.c[ev]; sg[ns].kind = 1; sg[ns].var = ev; sg[ns].eq = e; ns++; done[ev] = 1;
            for (int i = 0; i < n; i++) { DcQ f = a[i].c[ev]; if (dc_q_is_zero(f)) continue;
                DcQ r = dc_q_div(f, ce, &s->ovf);   /* row - r * e */
                for (int v = 0; v < nv; v++) a[i].c[v] = dc_q_sub(a[i].c[v], qmul(s, r, e.c[v]), &s->ovf);
                a[i].c[ev] = qint(s, 0); a[i].k = dc_q_sub(a[i].k, qmul(s, r, e.k), &s->ovf); }
            n = fm2_norm(s, a, n, nv); if (n < 0) { rc = 0; break; }
            continue; }
        long best = -1; int bv = -1;   /* (2) the cheapest variable */
        for (int v = 0; v < nv; v++) { if (done[v]) continue; long np = 0, nn = 0;
            for (int i = 0; i < n; i++) { int g = dc_q_sign(a[i].c[v]); if (g > 0) np++; else if (g < 0) nn++; }
            long cost = np * nn - np - nn; if (bv < 0 || cost < best) { best = cost; bv = v; } }
        long np = 0, nn = 0; for (int i = 0; i < n; i++) { int g = dc_q_sign(a[i].c[bv]); if (g > 0) np++; else if (g < 0) nn++; }
        long tot = (n - np - nn) + np * nn; if (tot > ST_FM_CAP) { rc = -1; break; }
        Con *b = malloc((size_t)(tot + 1) * sizeof *b); int bn = 0;
        for (int i = 0; i < n; i++) if (dc_q_is_zero(a[i].c[bv])) b[bn++] = a[i];
        for (int p = 0; p < n; p++) if (dc_q_sign(a[p].c[bv]) > 0)
            for (int q = 0; q < n; q++) if (dc_q_sign(a[q].c[bv]) < 0) {
                DcQ mp = dc_q_abs(a[q].c[bv]), mq = a[p].c[bv]; Con c;
                for (int i = 0; i < ST_MAXV; i++) c.c[i] = qadd(s, qmul(s, mp, a[p].c[i]), qmul(s, mq, a[q].c[i]));
                c.c[bv] = qint(s, 0); c.k = qadd(s, qmul(s, mp, a[p].k), qmul(s, mq, a[q].k)); c.strict = a[p].strict || a[q].strict;
                b[bn++] = c; }
        sg[ns].kind = 0; sg[ns].var = bv; sg[ns].rows = a; sg[ns].nr = n; ns++; done[bv] = 1;
        a = b; n = fm2_norm(s, a, bn, nv); if (n < 0) { rc = 0; break; } }
    if (rc == 1 && !s->ovf) for (int i = 0; i < n; i++) if (!con_holds_const(&a[i])) rc = 0;
    if (rc == 1 && !s->ovf) {
        for (int v = 0; v < ST_MAXV; v++) model[v] = qint(s, 0);
        for (int t = ns - 1; t >= 0; t--) { int v = sg[t].var;
            if (sg[t].kind == 1) { DcQ r = sg[t].eq.k;
                for (int w = 0; w < nv; w++) if (w != v) r = qadd(s, r, qmul(s, sg[t].eq.c[w], model[w]));
                model[v] = dc_q_div(dc_q_sub(qint(s, 0), r, &s->ovf), sg[t].eq.c[v], &s->ovf); continue; }
            int hl = 0, hu = 0, sl = 0, su = 0; DcQ L = qint(s, 0), U = qint(s, 0);
            for (int i = 0; i < sg[t].nr; i++) { const Con *c = &sg[t].rows[i]; int g = dc_q_sign(c->c[v]); if (!g) continue;
                DcQ rest = c->k;
                for (int w = 0; w < nv; w++) if (w != v) rest = qadd(s, rest, qmul(s, c->c[w], model[w]));
                DcQ bnd = dc_q_div(dc_q_sub(qint(s, 0), rest, &s->ovf), c->c[v], &s->ovf);
                if (g > 0) { int cm = hu ? dc_q_cmp(bnd, U) : -1; if (cm < 0 || (cm == 0 && c->strict)) { if (cm < 0) su = 0; U = bnd; su |= c->strict; } hu = 1; }
                else { int cm = hl ? dc_q_cmp(bnd, L) : 1; if (cm > 0 || (cm == 0 && c->strict)) { if (cm > 0) sl = 0; L = bnd; sl |= c->strict; } hl = 1; } }
            DcQ pick; /* same choice as the T-STATS model builder above */
            if (hl && hu) pick = dc_q_cmp(L, U) == 0 ? L : dc_q_div(qadd(s, L, U), qint(s, 2), &s->ovf);
            else if (hl) pick = sl ? qadd(s, L, qint(s, 1)) : L;
            else if (hu) pick = su ? qadd(s, U, qint(s, -1)) : U;
            else pick = qint(s, 0);
            model[v] = pick; } }
    for (int t = 0; t < ns; t++) if (sg[t].kind == 0) free(sg[t].rows);
    free(sg); free(a);
    if (s->ovf) { st_fail(s, 3, "exact arithmetic memory limit in the decision procedure"); return -1; }
    return rc;
}

/* ---------- case splitting on comparisons (DPLL over atoms, pruned by Fourier-Motzkin) ---------- */
#define ST_MAXCON 512
static int solve(St *s, T *F, Con *cons, int nc, int nv, DcQ *model) {
    if (s->bad) return -1;
    if (F->k == K_BOOL) return F->v ? (s->fm2 ? fm2(s, cons, nc, nv, model) : fm(s, cons, nc, nv, model)) : 0;
    if (nc > 0) { DcQ m[ST_MAXV]; int r = s->fm2 ? fm2(s, cons, nc, nv, m) : fm(s, cons, nc, nv, m); if (r <= 0) return r; }
    T *at = find_atom(F);
    if (!at) { st_fail(s, 2, "a formula without a decidable comparison (internal)"); return -1; }
    DcQ ca[ST_MAXV], ka, cb[ST_MAXV], kb;
    if (!linof(s, at->a[0], ca, &ka) || !linof(s, at->a[1], cb, &kb)) { st_fail(s, 1, "a comparison outside linear arithmetic"); return -1; }
    for (int i = 0; i < ST_MAXV; i++) ca[i] = dc_q_sub(ca[i], cb[i], &s->ovf);
    ka = dc_q_sub(ka, kb, &s->ovf);   /* the atom is  ca.x + ka  (<= / < / =)  0 */
    if (nc + 2 > ST_MAXCON) { st_fail(s, 3, "more than %d constraints on one branch (search limit)", ST_MAXCON); return -1; }
    int unk = 0;
    /* branches: 0 atom true; 1 atom false (for Eq: 1 is "<", 2 is ">") */
    int nb = at->k == K_EQ ? 3 : 2;
    for (int br = 0; br < nb; br++) {
        if (++s->branches > ST_BRANCH_CAP) { st_fail(s, 3, "StatsBranches cap %ld reached", ST_BRANCH_CAP); return -1; }
        int n2 = nc; Con *c = &cons[n2++];
        int neg = (at->k != K_EQ && br == 1) || (at->k == K_EQ && br == 2);
        for (int i = 0; i < ST_MAXV; i++) c->c[i] = neg ? dc_q_sub(qint(s, 0), ca[i], &s->ovf) : ca[i];
        c->k = neg ? dc_q_sub(qint(s, 0), ka, &s->ovf) : ka;
        if (at->k == K_EQ) { c->strict = br != 0;
            if (br == 0) { Con *d = &cons[n2++]; for (int i = 0; i < ST_MAXV; i++) d->c[i] = dc_q_sub(qint(s, 0), ca[i], &s->ovf); d->k = dc_q_sub(qint(s, 0), ka, &s->ovf); d->strict = 0; } }
        else c->strict = br == 0 ? at->k == K_LT : at->k != K_LT;   /* not (e <= 0) is -e < 0; not (e < 0) is -e <= 0 */
        size_t mark = s->np;
        T *F2 = assign(s, F, at, br == 0);
        int r = solve(s, F2, cons, n2, nv, model);
        pool_release(s, mark);
        if (r == 1) return 1;
        if (r < 0) { if (s->bad) return -1; unk = 1; }
    }
    return unk ? -1 : 0;
}
/* Decide F (closed over the obligation's variables).  1: a model, replayed (bv, rv set);
 * 0: unsatisfiable; -1: unknown (s->err says why when s->bad). */
static int decide(St *s, T *F, int *bv, DcQ *rv) {
    long total = 1; int dsz[ST_MAXB];
    for (int i = 0; i < s->nbv; i++) { dsz[i] = s->bvsym[i] ? (int)s->bvdom[i]->n - 1 : 2; total *= dsz[i] > 0 ? dsz[i] : 1;
        if (dsz[i] <= 0) return 0;
        if (total > 65536) { st_fail(s, 3, "more than 65536 Bool/symbol assignments (search limit)"); return -1; } }
    int asg[ST_MAXB] = { 0 }, unk = 0;
    for (long it = 0; it < total; it++) {
        long r = it; for (int i = 0; i < s->nbv; i++) { asg[i] = (int)(r % dsz[i]); r /= dsz[i]; }
        size_t mark = s->np;
        T *G = no_minmax(s, subst(s, F, asg, NULL));
        if (s->bad) return -1;
        Con *cons = malloc(ST_MAXCON * sizeof *cons); DcQ model[ST_MAXV];
        for (int v = 0; v < ST_MAXV; v++) model[v] = qint(s, 0);
        int rc = solve(s, G, cons, 0, s->nrv, model);
        free(cons); pool_release(s, mark);
        if (rc == 1) {
            T *R = subst(s, F, asg, model);   /* replay: plain evaluation, independent of the elimination */
            if (!is_b(R, 1)) { st_fail(s, 3, "a model of the negated obligation did not replay (procedure error)"); return -1; }
            memcpy(bv, asg, sizeof asg); memcpy(rv, model, sizeof model); return 1;
        }
        if (rc < 0) { if (s->bad) return -1; unk = 1; }
    }
    return unk ? -1 : 0;
}

/* ---------- obligations of a Statistic (Definition 3.1; ls_eval.check_statistic) ---------- */
static Sx *L2(const char *h, Sx *a) { Sx *l = sx_list(); sx_push(l, sx_sym(h)); if (a) sx_push(l, a); return l; }
static const char *lhead(const Sx *label) { return label->kind == SX_SYM ? label->text : (label->n && label->items[0]->kind == SX_SYM ? label->items[0]->text : ""); }
typedef struct { const Sx *ent; const Sx *owner; } Ent;
static int entries(St *s, const char *mach, const char *kind, Ent *out, int n, int depth) {
    const Sx *md = decl(s, "Machine", mach);
    if (!md) return n;
    if (depth > 8) { st_fail(s, 1, "machine %s: a chain of more than 8 Like/ActionsOf links (or a cycle)", mach); return n; }
    const char *lk = fsym(md, "Like");   /* (Like N): the machine has N's Action, Observe and Merge entries (model.c admit_like, ls_eval.entries l.527-529:
                                            Like is read first and replaces the machine's own entries) */
    if (lk) { const Sx *sv = s->cur; s->cur = modof(s, md);
              if (!decl(s, "Machine", lk)) st_fail(s, 2, "machine %s: field Like names no declared machine (%s)", mach, lk);
              else n = entries(s, lk, kind, out, n, depth + 1);
              s->cur = sv; return n; }
    for (size_t i = 2; i < md->n && n < 64; i++) if (sx_head_is(md->items[i], kind)) { out[n].ent = md->items[i]; out[n++].owner = md; }
    const char *ao = fsym(md, "ActionsOf");
    if (ao && strcmp(kind, "Observe")) { const Sx *sv = s->cur; s->cur = modof(s, md); n = entries(s, ao, kind, out, n, depth + 1); s->cur = sv; }   /* a view inherits actions and merges, not queries */
    return n;
}
static T *call_map(St *s, const Sx *m, const Env *e, T *arg) {   /* m: a map name or (map p ..); arg appended */
    T *v[16]; int n = 0; const char *mn;
    if (m->kind == SX_SYM) mn = m->text;
    else { if (!m->n || m->items[0]->kind != SX_SYM || m->n > 15) { st_fail(s, 2, "a malformed map reference"); return bconst(s, 0); }
        mn = m->items[0]->text; for (size_t i = 1; i < m->n; i++) v[n++] = eval(s, m->items[i], e); }
    const Sx *md = decl(s, "Map", mn);
    if (!md) { st_fail(s, 2, "unknown map %s", mn); return bconst(s, 0); }
    v[n++] = arg; return apply(s, md, v, n);
}
static T *call_map_in(St *s, const Sx *m, const Sx *mp, const Env *e, T *arg) { const Sx *sv = s->cur; s->cur = m; T *r = call_map(s, mp, e, arg); s->cur = sv; return r; }
static T *fresh_m(St *s, const Sx *m, const char *cn, const char *lb) { const Sx *sv = s->cur; s->cur = m; T *r = fresh(s, cn, lb); s->cur = sv; return r; }
static T *member_m(St *s, const Sx *m, const char *cn, T *t) { const Sx *sv = s->cur; s->cur = m; T *r = member(s, cn, t); s->cur = sv; return r; }
typedef struct { int nobl; char name[64][48]; int res[64]; int wi; int wbv[ST_MAXB]; DcQ wrv[ST_MAXV];
                 int wnrv, wnbv; char wrvn[ST_MAXV][48], wbvn[ST_MAXB][48]; const Sx *wdom[ST_MAXB]; int wsym[ST_MAXB]; } Obl;
static void reset_vars(St *s) { s->nrv = s->nbv = 0; s->branches = 0; }
static void run_obl(St *s, Obl *o, const char *name, T *F) {
    if (s->bad || o->nobl >= 64) { if (!s->bad) st_fail(s, 1, "more than 64 obligations"); return; }
    int k = o->nobl++; snprintf(o->name[k], 48, "%s", name);
    int bv[ST_MAXB]; DcQ rv[ST_MAXV];
    int r = decide(s, F, bv, rv);
    if (s->bad == 3) { o->res[k] = -1; s->bad = 0; return; }   /* a limit: Unknown for this obligation (reason kept in err) */
    o->res[k] = r;
    if (r == 1 && o->wi < 0) {
        o->wi = k; memcpy(o->wbv, bv, sizeof bv); memcpy(o->wrv, rv, sizeof rv); o->wnrv = s->nrv; o->wnbv = s->nbv;
        for (int i = 0; i < s->nrv; i++) memcpy(o->wrvn[i], s->rvname[i], 48);
        for (int i = 0; i < s->nbv; i++) { memcpy(o->wbvn[i], s->bvname[i], 48); o->wdom[i] = s->bvdom[i]; o->wsym[i] = s->bvsym[i]; }
    }
}
static void stat_obligations(St *s, const Sx *sd, Obl *o, char *missing, size_t ml) {
    s->cur = modof(s, sd); const Sx *sm = s->cur;
    const char *mach = fsym(sd, "Of"), *encn = fsym(sd, "Encode");
    const Sx *md = mach ? decl(s, "Machine", mach) : NULL, *encd = encn ? decl(s, "Map", encn) : NULL;
    const char *states = fsym(md, "States"); const Sx *mm = md ? modof(s, md) : sm;
    if (!md || !encd || !states) { st_fail(s, 2, "Statistic %s: needs (Of <machine>) and (Encode <map>) naming declared ones", sd->items[1]->text); return; }
    Ent ents[64]; int ne;
    /* missing entries first (InvalidInput) */
    ne = entries(s, mach, "Action", ents, 0, 0);
    for (int i = 0; i < ne; i++) { const char *h = lhead(ents[i].ent->items[1]); int f = 0;
        for (size_t j = 2; j < sd->n; j++) if (sx_head_is(sd->items[j], "Step") && sd->items[j]->n >= 3 && !strcmp(lhead(sd->items[j]->items[1]), h)) f = 1;
        if (!f) { size_t l = strlen(missing); snprintf(missing + l, ml - l, "%sStep %s", l ? ", " : "", h); } }
    int nq = entries(s, mach, "Observe", ents, 0, 0);
    for (int i = 0; i < nq; i++) { const char *h = lhead(ents[i].ent->items[1]); int f = 0;
        for (size_t j = 2; j < sd->n; j++) if (sx_head_is(sd->items[j], "Read") && sd->items[j]->n >= 3 && sx_is_sym(sd->items[j]->items[1], h)) f = 1;
        if (!f) { size_t l = strlen(missing); snprintf(missing + l, ml - l, "%sRead %s", l ? ", " : "", h); } }
    int nm = entries(s, mach, "Merge", ents, 0, 0);
    for (int i = 0; i < nm; i++) { const char *h = lhead(ents[i].ent->items[1]); int f = 0;
        for (size_t j = 2; j < sd->n; j++) if (sx_head_is(sd->items[j], "MergeStep") && sd->items[j]->n >= 3 && sx_is_sym(sd->items[j]->items[1], h)) f = 1;
        if (!f) { size_t l = strlen(missing); snprintf(missing + l, ml - l, "%sMergeStep %s", l ? ", " : "", h); } }
    if (*missing) return;
    char nm2[64];
    ne = entries(s, mach, "Action", ents, 0, 0);
    for (int i = 0; i < ne && !s->bad; i++) {
        const Sx *en = ents[i].ent, *label = en->items[1], *om = modof(s, ents[i].owner); const char *h = lhead(label);
        const Sx *st = NULL;
        for (size_t j = 2; j < sd->n; j++) if (sx_head_is(sd->items[j], "Step") && sd->items[j]->n >= 3 && !strcmp(lhead(sd->items[j]->items[1]), h)) st = sd->items[j];
        for (int pass = 0; pass < 2 && !s->bad; pass++) {   /* 0: closed, 1: step */
            reset_vars(s); Env e = { 0 };
            T *x = fresh_m(s, mm, states, "x"), *pdom = bconst(s, 1);
            for (size_t j = 3; j < en->n; j++) if (sx_head_is(en->items[j], "For") && en->items[j]->n == 3) {
                const char *v = en->items[j]->items[1]->text, *c = en->items[j]->items[2]->text;
                T *pv = fresh_m(s, om, c, v); pdom = t_and2(s, pdom, member_m(s, om, c, pv)); bind(s, &e, v, pv); }
            if (s->bad) return;
            T *dom = member_m(s, mm, states, x), *y = call_map_in(s, om, en->items[2], &e, x), *F;
            if (pass == 0) F = t_and2(s, t_and2(s, dom, pdom), t_not(s, member_m(s, mm, states, y)));
            else {
                Env se = { 0 }; const Sx *sl = st->items[1];   /* the Step label's variables take the action label's values */
                if (sl->kind == SX_LIST && label->kind == SX_LIST)
                    for (size_t j = 1; j < sl->n && j < label->n; j++) { T *vv = eval(s, label->items[j], &e); bind(s, &se, sl->items[j]->text, vv); }
                T *ex = call_map_in(s, sm, fld(sd, "Encode")->items[1], &e, x);
                T *ey = call_map_in(s, sm, fld(sd, "Encode")->items[1], &e, y);
                T *sx = call_map_in(s, sm, st->items[2], &se, ex);
                F = t_and2(s, t_and2(s, dom, pdom), t_not(s, t_eq(s, ey, sx)));
            }
            if (s->bad) return;
            snprintf(nm2, sizeof nm2, "%s %s", pass ? "step" : "closed", h); run_obl(s, o, nm2, F);
        }
    }
    nq = entries(s, mach, "Observe", ents, 0, 0);
    for (int i = 0; i < nq && !s->bad; i++) {
        const Sx *en = ents[i].ent, *om = modof(s, ents[i].owner); const char *h = lhead(en->items[1]); const Sx *rd = NULL;
        for (size_t j = 2; j < sd->n; j++) if (sx_head_is(sd->items[j], "Read") && sd->items[j]->n >= 3 && sx_is_sym(sd->items[j]->items[1], h)) rd = sd->items[j];
        reset_vars(s); Env e = { 0 };
        T *x = fresh_m(s, mm, states, "x"); if (s->bad) return;
        T *q = call_map_in(s, om, en->items[2], &e, x), *ex = call_map_in(s, sm, fld(sd, "Encode")->items[1], &e, x), *r = call_map_in(s, sm, rd->items[2], &e, ex);
        if (s->bad) return;
        snprintf(nm2, sizeof nm2, "read %s", h); run_obl(s, o, nm2, t_and2(s, member_m(s, mm, states, x), t_not(s, t_eq(s, q, r))));
    }
    nm = entries(s, mach, "Merge", ents, 0, 0);
    for (int i = 0; i < nm && !s->bad; i++) {
        const Sx *en = ents[i].ent, *om = modof(s, ents[i].owner); const char *h = lhead(en->items[1]); const Sx *ms = NULL;
        for (size_t j = 2; j < sd->n; j++) if (sx_head_is(sd->items[j], "MergeStep") && sd->items[j]->n >= 3 && sx_is_sym(sd->items[j]->items[1], h)) ms = sd->items[j];
        for (int pass = 0; pass < 2 && !s->bad; pass++) {
            reset_vars(s); Env e = { 0 };
            T *x = fresh_m(s, mm, states, "x"), *y = fresh_m(s, mm, states, "y"); if (s->bad) return;
            T *xy = mk(s, K_TUP, S_TUP, 2); xy->a[0] = x; xy->a[1] = y;
            T *dom = t_and2(s, member_m(s, mm, states, x), member_m(s, mm, states, y)), *z = call_map_in(s, om, en->items[2], &e, xy), *F;
            if (pass == 0) F = t_and2(s, dom, t_not(s, member_m(s, mm, states, z)));
            else { T *ee = mk(s, K_TUP, S_TUP, 2); const Sx *enc = fld(sd, "Encode")->items[1];
                ee->a[0] = call_map_in(s, sm, enc, &e, x); ee->a[1] = call_map_in(s, sm, enc, &e, y);
                F = t_and2(s, dom, t_not(s, t_eq(s, call_map_in(s, sm, enc, &e, z), call_map_in(s, sm, ms->items[2], &e, ee)))); }
            if (s->bad) return;
            snprintf(nm2, sizeof nm2, "%s %s", pass ? "merge" : "closed", h); run_obl(s, o, nm2, F);
        }
    }
}

/* ---------- results ---------- */
static Sx *result(const char *status, const char *mn, const char *reason) {
    Sx *l = L2("Result", L2("Status", sx_sym(status)));
    Sx *b = L2("Binding", L2("Module", sx_sym(mn))); sx_push(l, b);
    if (reason) sx_push(l, L2("Reason", sx_str(reason)));
    return l;
}
static Sx *qval(DcQ q) { char buf[256]; return sx_sym(dc_q_str(q, buf, sizeof buf)); }
static Sx *stat_result(St *s, const char *mn, const Sx *sd, const char *method) {
    Obl o; memset(&o, 0, sizeof o); o.wi = -1; char missing[300] = "";
    { const Sx *sv = s->cur; stat_obligations(s, sd, &o, missing, sizeof missing); s->cur = sv; }
    const char *nm = sd->items[1]->text;
    if (*missing) { char r[400]; snprintf(r, sizeof r, "Statistic %s lacks %s (doc05 l.479: InvalidInput)", nm, missing); return result("InvalidInput", mn, r); }
    if (s->bad) return result(s->bad == 2 ? "InvalidInput" : "Unsupported", mn, s->err);
    int unk = 0; for (int i = 0; i < o.nobl; i++) if (o.res[i] < 0) unk = 1;
    const char *status = o.wi >= 0 ? "Refuted" : unk ? "Unknown" : "Conditional";
    Sx *res = result(status, mn, NULL), *b = sx_find(res, "Binding", 1);
    sx_push(b, L2("Subject", sx_sym(nm))); sx_push(b, L2("Machine", sx_sym(fsym(sd, "Of"))));
    sx_push(b, L2("Method", sx_sym(method)));
    Sx *qs = L2("Queries", NULL), *as = L2("Actions", NULL);
    for (size_t j = 2; j < sd->n; j++) {
        if (sx_head_is(sd->items[j], "Read") && sd->items[j]->n >= 2) sx_push(qs, sx_copy(sd->items[j]->items[1]));
        if (sx_head_is(sd->items[j], "Step") && sd->items[j]->n >= 2) sx_push(as, sx_sym(lhead(sd->items[j]->items[1]))); }
    sx_push(b, qs); sx_push(b, as);
    Sx *ob = L2("Obligations", NULL);
    for (int i = 0; i < o.nobl; i++) { Sx *e = sx_list(); sx_push(e, sx_str(o.name[i]));
        sx_push(e, sx_sym(o.res[i] == 0 ? "Unsat" : o.res[i] == 1 ? "Sat" : "Unknown")); sx_push(ob, e); }
    sx_push(res, ob);
    if (o.wi >= 0) {
        Sx *w = L2("Witness", L2("Obligation", sx_str(o.name[o.wi]))), *vals = L2("Values", NULL);
        for (int i = 0; i < o.wnrv; i++) { Sx *e = sx_list(); sx_push(e, sx_str(o.wrvn[i])); sx_push(e, qval(o.wrv[i])); sx_push(vals, e); }
        for (int i = 0; i < o.wnbv; i++) { Sx *e = sx_list(); sx_push(e, sx_str(o.wbvn[i]));
            sx_push(e, o.wsym[i] ? sx_sym(o.wdom[i]->items[1 + o.wbv[i]]->text) : sx_sym(o.wbv[i] ? "True" : "False")); sx_push(vals, e); }
        sx_push(w, vals); sx_push(res, w);
        sx_push(res, L2("Assurance", NULL)); Sx *au = sx_find(res, "Assurance", 1);
        sx_push(au, L2("Ground", sx_sym("Witness"))); sx_push(au, L2("Replayed", sx_sym("True")));
        char r[200]; snprintf(r, sizeof r, "obligation %s fails; the witness was replayed by evaluation", o.name[o.wi]);
        sx_push(res, L2("Reason", sx_str(r)));
    } else if (unk) {
        char r[480]; snprintf(r, sizeof r, "an obligation reached a limit of the decision procedure: %s", s->err[0] ? s->err : "limit");
        sx_push(res, L2("Reason", sx_str(r)));
    } else {
        Sx *a = L2("Assumptions", NULL), *tb = L2("TrustedBackend", sx_sym("dcalc-lra"));
        sx_push(tb, sx_sym("stats-1")); sx_push(tb, sx_sym("FourierMotzkin")); sx_push(a, tb); sx_push(res, a);
        Sx *au = L2("Assurance", L2("Ground", sx_sym("TrustedBackend"))); sx_push(au, L2("Replayed", sx_sym("False"))); sx_push(res, au);
        char r[200]; snprintf(r, sizeof r, "%d obligations, each negation unsatisfiable by dcalc-lra (exact Fourier-Motzkin, not proof-checked)", o.nobl);
        sx_push(res, L2("Reason", sx_str(r)));
    }
    return res;
}
/* Proposition 4.3 with its premise checked (doc05 l.655-668; ls_eval.check_lift) */
static Sx *lift_result(St *s, const char *mn, const Sx *kd) {
    const char *kn = kd->items[1]->text, *store = fsym(kd, "Of"), *item = fsym(kd, "Item"), *view = fsym(kd, "View");
    const Sx *sd = store ? decl(s, "Store", store) : NULL, *xd = item ? decl(s, "Statistic", item) : NULL;
    const char *M = fsym(sd, "Of"), *S_of = fsym(xd, "Of"); char r[400];
    if (!sd || !xd || !M || !S_of) { snprintf(r, sizeof r, "Keyed %s: needs (Of <Store>) and (Item <Statistic>) naming declared ones", kn); return result("InvalidInput", mn, r); }
    const Sx *kmod = s->cur;   /* machines are compared as declarations, not as names */
    s->cur = modof(s, sd); const Sx *Md = decl(s, "Machine", M);
    s->cur = modof(s, xd); const Sx *Sd = decl(s, "Machine", S_of);
    s->cur = kmod; const Sx *Vd = view ? decl(s, "Machine", view) : NULL;
    if (!Md || !Sd) { snprintf(r, sizeof r, "Keyed %s: the store's item machine %s or the statistic's machine %s is not declared", kn, M, S_of); return result("InvalidInput", mn, r); }
    const char *bound = M; const Sx *Bd = Md;
    if (!view) {
        if (Sd != Md) { snprintf(r, sizeof r, "Keyed %s: %s is a statistic of %s, not of the store's item machine %s; declare (View %s) to index that view", kn, item, S_of, M, S_of); return result("InvalidInput", mn, r); }
    } else {
        const Sx *vd = Vd, *aod = NULL, *vsd = NULL, *msd = NULL;
        const char *ao = fsym(vd, "ActionsOf"), *vs = fsym(vd, "States"), *ms = fsym(Md, "States");
        if (vd) { s->cur = modof(s, vd); aod = ao ? decl(s, "Machine", ao) : NULL; vsd = vs ? decl(s, "Carrier", vs) : NULL; }
        s->cur = modof(s, Md); msd = ms ? decl(s, "Carrier", ms) : NULL; s->cur = kmod;
        if (!vd || !aod || aod != Md || !vsd || vsd != msd) { snprintf(r, sizeof r, "Keyed %s: %s is not a view of %s (same states, ActionsOf %s)", kn, view, M, M); return result("InvalidInput", mn, r); }
        if (Sd != vd) { snprintf(r, sizeof r, "Keyed %s: %s is a statistic of %s, not of the declared view %s", kn, item, S_of, view); return result("InvalidInput", mn, r); }
        bound = view; Bd = vd;
    }
    for (size_t j = 2; j < sd->n; j++) if (sx_head_is(sd->items[j], "Global"))   /* ours: a global action must be an action of the item machine */
        for (size_t k = 1; k < sd->items[j]->n; k++) { const char *g = sd->items[j]->items[k]->text; Ent ents[64]; s->cur = modof(s, Md); int ne = entries(s, M, "Action", ents, 0, 0), f = 0; s->cur = kmod;
            for (int i = 0; i < ne; i++) if (!strcmp(lhead(ents[i].ent->items[1]), g)) f = 1;
            if (!f) { snprintf(r, sizeof r, "Store %s: (Global %s) is not an action of its item machine %s", store, g, M); return result("InvalidInput", mn, r); } }
    Sx *res = stat_result(s, mn, xd, "Lift"), *b = sx_find(res, "Binding", 1);
    if (b && (sx_find(res, "Obligations", 1))) {
        Sx *sub = sx_find(b, "Subject", 1); if (sub) { sx_free(sub->items[1]); sub->items[1] = sx_sym(kn); }
        sx_push(b, L2("Store", sx_sym(store))); sx_push(b, L2("ItemMachine", sx_sym(M))); sx_push(b, L2("BoundTo", sx_sym(bound)));
        sx_push(b, L2("Premise", sx_sym(item)));
        Sx *bq = L2("BoundQueries", NULL); Ent ents[64]; s->cur = modof(s, Bd); int nq = entries(s, bound, "Observe", ents, 0, 0); s->cur = kmod;
        for (int i = 0; i < nq; i++) sx_push(bq, sx_sym(lhead(ents[i].ent->items[1])));
        sx_push(b, bq);
    }
    return res;
}
Sx *dc_req_statistic(const Sx *all, const Sx *mod, const char *mn, const Sx *req) {
    St s; memset(&s, 0, sizeof s); s.all = all; s.mod = s.cur = mod;
    if (req->n < 2 || req->items[1]->kind != SX_SYM) return result("InvalidInput", mn, "CheckStatistic expects (CheckStatistic <Statistic or Keyed> (Method m))");
    const char *nm = req->items[1]->text, *method = "Symbolic";
    const Sx *mf = sx_find(req, "Method", 2);
    if (mf && mf->n == 2 && mf->items[1]->kind == SX_SYM) method = mf->items[1]->text;
    const Sx *sd = decl(&s, "Statistic", nm), *kd = decl(&s, "Keyed", nm); Sx *res;
    size_t mark = dc_q_arena_mark();
    if (!sd && !kd) res = result("InvalidInput", mn, "CheckStatistic: the subject names no Statistic or Keyed declaration");
    else if (kd && strcmp(method, "Lift")) res = result("InvalidInput", mn, "CheckStatistic on a Keyed index takes (Method Lift)");
    else if (sd && strcmp(method, "Symbolic")) {
        char r[200]; snprintf(r, sizeof r, "CheckStatistic (Method %s) is not implemented; only Symbolic (and Lift on a Keyed index) are (docs/STATISTICS.md)", method);
        res = result("Unsupported", mn, r); }
    else res = kd ? lift_result(&s, mn, kd) : stat_result(&s, mn, sd, "Symbolic");
    st_free_terms(&s);
    (void)mark;
    return res;
}

/* ---------- T-FOR-NONSYM (worked examples step 15, beyond release only): CheckNow and
 * CheckUpdates on a Representation whose machine has (For $v C) over a non-symbol carrier.
 * The bound variable is universally quantified; each obligation's negation is decided by the
 * procedure above (never by enumerating C).  W05 l.361-368, l.423-431; docs/FOR_SYMBOLIC.md ---------- */
static void defect_obligations(St *s, const char *rq, const Sx *rd, Obl *o) {
    const Sx *rm = modof(s, rd); s->cur = rm;
    const char *mach = fsym(rd, "Of"); const Sx *ef = fld(rd, "Encode"), *enc = ef && ef->n == 2 ? ef->items[1] : NULL;
    const Sx *md = mach ? decl(s, "Machine", mach) : NULL; const char *states = fsym(md, "States");
    if (!md || !enc || !states) { st_fail(s, 2, "Representation %s: needs (Of <machine>) and (Encode <map>) naming declared ones", rd->items[1]->text); return; }
    for (size_t j = 2; j < rd->n; j++) if (!sx_head_is(rd->items[j], "Of") && !sx_head_is(rd->items[j], "Encode")) {
        st_fail(s, 1, "symbolic For: a Representation field other than Of and Encode (%s) is not built (ours, docs/FOR_SYMBOLIC.md)", lhead(rd->items[j])); return; }
    const Sx *mm = modof(s, md); Ent ents[64]; char nm2[64];
    if (entries(s, mach, "Merge", ents, 0, 0) > 0) { st_fail(s, 1, "symbolic For: a machine with Merge entries is not built (ours, docs/FOR_SYMBOLIC.md)"); return; }
    if (s->bad) return;
    if (!strcmp(rq, "CheckNow")) {   /* (R): e(x) = e(y) -> o_q(x) = o_q(y), every query q */
        int nq = entries(s, mach, "Observe", ents, 0, 0);
        for (int i = 0; i < nq && !s->bad; i++) {
            const Sx *en = ents[i].ent, *om = modof(s, ents[i].owner);
            if (en->n < 3) { st_fail(s, 2, "machine %s: a malformed Observe entry", mach); return; }
            reset_vars(s); Env e = { 0 };
            T *x = fresh_m(s, mm, states, "x"), *y = fresh_m(s, mm, states, "y"); if (s->bad) return;
            T *dom = t_and2(s, member_m(s, mm, states, x), member_m(s, mm, states, y));
            T *same = t_eq(s, call_map_in(s, rm, enc, &e, x), call_map_in(s, rm, enc, &e, y));
            T *diff = t_not(s, t_eq(s, call_map_in(s, om, en->items[2], &e, x), call_map_in(s, om, en->items[2], &e, y)));
            if (s->bad) return;
            snprintf(nm2, sizeof nm2, "now %s", lhead(en->items[1])); run_obl(s, o, nm2, t_and2(s, t_and2(s, dom, same), diff));
        }
        return;
    }
    /* (U): closure of every action family first, then e(x) = e(y) -> e(T_a(x,p)) = e(T_a(y,p)) */
    int ne = entries(s, mach, "Action", ents, 0, 0);
    for (int pass = 0; pass < 2 && !s->bad; pass++)
        for (int i = 0; i < ne && !s->bad; i++) {
            const Sx *en = ents[i].ent, *om = modof(s, ents[i].owner);
            if (en->n < 3) { st_fail(s, 2, "machine %s: a malformed Action entry", mach); return; }
            reset_vars(s); Env e = { 0 }; T *pdom = bconst(s, 1);
            T *x = fresh_m(s, mm, states, "x"), *y = pass ? fresh_m(s, mm, states, "y") : NULL;
            for (size_t j = 3; j < en->n; j++) {
                if (!sx_head_is(en->items[j], "For") || en->items[j]->n != 3 || en->items[j]->items[1]->kind != SX_SYM || en->items[j]->items[2]->kind != SX_SYM) {
                    st_fail(s, 1, "symbolic For: an Action field other than (For $v C) is not built (ours)"); return; }
                const char *v = en->items[j]->items[1]->text, *c = en->items[j]->items[2]->text;
                T *pv = fresh_m(s, om, c, v); pdom = t_and2(s, pdom, member_m(s, om, c, pv)); bind(s, &e, v, pv); }
            if (s->bad) return;
            T *F, *tx = call_map_in(s, om, en->items[2], &e, x);
            if (!pass) F = t_and2(s, t_and2(s, member_m(s, mm, states, x), pdom), t_not(s, member_m(s, mm, states, tx)));
            else {
                T *ty = call_map_in(s, om, en->items[2], &e, y);
                T *dom = t_and2(s, t_and2(s, member_m(s, mm, states, x), member_m(s, mm, states, y)), pdom);
                T *same = t_eq(s, call_map_in(s, rm, enc, &e, x), call_map_in(s, rm, enc, &e, y));
                T *diff = t_not(s, t_eq(s, call_map_in(s, rm, enc, &e, tx), call_map_in(s, rm, enc, &e, ty)));
                F = t_and2(s, t_and2(s, dom, same), diff); }
            if (s->bad) return;
            snprintf(nm2, sizeof nm2, "%s %s", pass ? "update" : "closed", lhead(en->items[1])); run_obl(s, o, nm2, F);
        }
}
static Sx *defect_result(St *s, const char *mn, const char *rq, const Sx *rd) {
    Obl o; memset(&o, 0, sizeof o); o.wi = -1;
    { const Sx *sv = s->cur; defect_obligations(s, rq, rd, &o); s->cur = sv; }
    if (s->bad == 2 && (!strcmp(s->err, "unknown carrier Int") || !strcmp(s->err, "unknown carrier Nat"))) {   /* a builtin type outside the fragment */
        char r[400]; snprintf(r, sizeof r, "symbolic For: the carrier type %.40s is outside the dcalc-lra fragment (Rational, Bool, enumerated symbols); integer arithmetic is not built (ours, docs/FOR_SYMBOLIC.md)", s->err + 16);
        return result("Unsupported", mn, r); }
    if (s->bad) return result(s->bad == 2 ? "InvalidInput" : s->bad == 3 ? "Unknown" : "Unsupported", mn, s->err);
    int unk = 0; for (int i = 0; i < o.nobl; i++) if (o.res[i] < 0) unk = 1;
    int closed = o.wi >= 0 && !strncmp(o.name[o.wi], "closed ", 7);
    const char *status = closed ? "InvalidInput" : o.wi >= 0 ? "Refuted" : !unk ? "Conditional" : "Unknown";
    Sx *res = result(status, mn, NULL), *b = sx_find(res, "Binding", 1);
    sx_push(b, L2("Subject", sx_sym(rd->items[1]->text))); sx_push(b, L2("Machine", sx_sym(fsym(rd, "Of"))));
    sx_push(b, L2("Request", sx_sym(rq))); sx_push(b, L2("Method", sx_sym("SymbolicFor")));
    Sx *ob = L2("Obligations", NULL);
    for (int i = 0; i < o.nobl; i++) { Sx *e = sx_list(); sx_push(e, sx_str(o.name[i]));
        sx_push(e, sx_sym(o.res[i] == 0 ? "Unsat" : o.res[i] == 1 ? "Sat" : "Unknown")); sx_push(ob, e); }
    sx_push(res, ob);
    if (o.wi >= 0) {
        Sx *w = L2("Witness", L2("Obligation", sx_str(o.name[o.wi]))), *vals = L2("Values", NULL);
        for (int i = 0; i < o.wnrv; i++) { Sx *e = sx_list(); sx_push(e, sx_str(o.wrvn[i])); sx_push(e, qval(o.wrv[i])); sx_push(vals, e); }
        for (int i = 0; i < o.wnbv; i++) { Sx *e = sx_list(); sx_push(e, sx_str(o.wbvn[i]));
            sx_push(e, o.wsym[i] ? sx_sym(o.wdom[i]->items[1 + o.wbv[i]]->text) : sx_sym(o.wbv[i] ? "True" : "False")); sx_push(vals, e); }
        sx_push(w, vals); sx_push(res, w);
        Sx *au = L2("Assurance", L2("Ground", sx_sym("Witness"))); sx_push(au, L2("Replayed", sx_sym("True"))); sx_push(res, au);
        char r[240];
        if (closed) snprintf(r, sizeof r, "obligation %s fails: the action leaves the States carrier (ours: the update defect needs maps into X); the witness was replayed by evaluation", o.name[o.wi]);
        else snprintf(r, sizeof r, "obligation %s fails; the witness was replayed by evaluation", o.name[o.wi]);
        sx_push(res, L2("Reason", sx_str(r)));
    } else if (unk) {
        char r[480]; snprintf(r, sizeof r, "an obligation reached a limit of the decision procedure: %s", s->err[0] ? s->err : "limit");
        sx_push(res, L2("Reason", sx_str(r)));
    } else {
        Sx *a = L2("Assumptions", NULL), *tb = L2("TrustedBackend", sx_sym("dcalc-lra"));
        sx_push(tb, sx_sym("stats-1")); sx_push(tb, sx_sym("FourierMotzkin")); sx_push(a, tb); sx_push(res, a);
        Sx *au = L2("Assurance", L2("Ground", sx_sym("TrustedBackend"))); sx_push(au, L2("Replayed", sx_sym("False"))); sx_push(res, au);
        char r[220]; snprintf(r, sizeof r, "%d obligations over the symbolic carrier, each negation unsatisfiable by dcalc-lra (exact Fourier-Motzkin, not proof-checked)", o.nobl);
        sx_push(res, L2("Reason", sx_str(r)));
    }
    return res;
}
Sx *dc_req_for_symbolic(const Sx *all, const Sx *mod, const char *mn, const Sx *req) {
    St s; memset(&s, 0, sizeof s); s.all = all; s.mod = s.cur = mod;
    const char *h = req->n && req->items[0]->kind == SX_SYM ? req->items[0]->text : "";
    if (!strcmp(h, "CheckBlockPartition")) return dc_req_sym_partition(all, mod, mn, req);   /* T-LS-MOTIVATION: ops_symbp.c */
    if (!strcmp(h, "CheckImplementation")) return dc_req_sym_impl(all, mod, mn, req);        /* T-LS-MOTIVATION: ops_symimpl.c */
    if (strcmp(h, "CheckNow") && strcmp(h, "CheckUpdates")) {
        char r[300]; snprintf(r, sizeof r, "symbolic For (beyond release): %s on a machine with (For $v C) over a non-symbol carrier is not built; only CheckNow and CheckUpdates are (docs/FOR_SYMBOLIC.md)", h);
        return result("Unsupported", mn, r); }
    if (req->n != 2 || req->items[1]->kind != SX_SYM) return NULL;
    const Sx *rd = decl(&s, "Representation", req->items[1]->text);
    if (!rd) return NULL;   /* not a Representation: keep the release path's answer */
    Sx *res = defect_result(&s, mn, h, rd);
    st_free_terms(&s);
    return res;
}

/* ---------- T-LS-MOTIVATION (beyond release only): the interface of ops_lra.h ---------- */
struct LraCtx { St s; int bv[ST_MAXB]; DcQ rv[ST_MAXV]; int has_model; };
LraCtx *lra_new(const Sx *all, const Sx *mod) { LraCtx *c = calloc(1, sizeof *c); if (c) { c->s.all = all; c->s.mod = c->s.cur = mod; c->s.fm2 = 1; } return c; }
void lra_free(LraCtx *c) { if (c) { st_free_terms(&c->s); free(c); } }
int lra_bad(const LraCtx *c) { return c->s.bad; }
const char *lra_err(const LraCtx *c) { return c->s.err; }
void lra_clear_limit(LraCtx *c) { if (c->s.bad == 3) c->s.bad = 0; }
void lra_fail(LraCtx *c, int kind, const char *msg) { st_fail(&c->s, kind, "%s", msg); }
void lra_reset_vars(LraCtx *c) { reset_vars(&c->s); c->has_model = 0; }
const Sx *lra_decl(LraCtx *c, const char *head, const char *name) { const Sx *sv = c->s.cur; c->s.cur = c->s.mod; const Sx *d = decl(&c->s, head, name); c->s.cur = sv; return d; }
const Sx *lra_modof(LraCtx *c, const Sx *d) { return modof(&c->s, d); }
int lra_entries(LraCtx *c, const char *mach, const char *kind, const Sx **ent, const Sx **om, int max) {
    Ent e[64]; const Sx *sv = c->s.cur; c->s.cur = c->s.mod; int n = entries(&c->s, mach, kind, e, 0, 0); c->s.cur = sv;
    if (n > max) n = max;
    for (int i = 0; i < n; i++) { ent[i] = e[i].ent; om[i] = modof(&c->s, e[i].owner); }
    return n;
}
LraT *lra_fresh(LraCtx *c, const Sx *mod, const char *carrier, const char *label) {
    T *r = fresh_m(&c->s, mod, carrier, label); St *s = &c->s;
    if (s->bad == 2 && (!strcmp(s->err, "unknown carrier Int") || !strcmp(s->err, "unknown carrier Nat"))) {   /* a builtin type outside the fragment, as step 15 */
        char ty[8]; snprintf(ty, sizeof ty, "%.7s", s->err + 16); s->bad = 0;
        st_fail(s, 1, "the carrier type %s is outside the dcalc-lra fragment (Rational, Bool, enumerated symbols); integer arithmetic is not built (ours, docs/LS_MOTIVATION.md)", ty); }
    return r;
}
LraT *lra_member(LraCtx *c, const Sx *mod, const char *carrier, LraT *t) { return member_m(&c->s, mod, carrier, t); }
LraT *lra_call(LraCtx *c, const Sx *mod, const Sx *mp, const char **names, LraT **vals, int nb, LraT *arg) {
    Env e = { 0 }; for (int i = 0; i < nb; i++) bind(&c->s, &e, names[i], vals[i]);
    return call_map_in(&c->s, mod, mp, &e, arg);
}
LraT *lra_eval(LraCtx *c, const Sx *mod, const Sx *x) {
    St *s = &c->s; const Sx *sv = s->cur; s->cur = mod; Env e = { 0 }; T *r;
    const Sx *cd = x->kind == SX_SYM ? decl(s, "Const", x->text) : NULL;
    if (cd && cd->n >= 4) { s->cur = modof(s, cd); r = eval(s, cd->items[3], &e); }
    else r = eval(s, x, &e);
    s->cur = sv; return r;
}
LraT *lra_bool(LraCtx *c, int b) { return bconst(&c->s, b); }
LraT *lra_num(LraCtx *c, DcQ q) { return num(&c->s, q); }
LraT *lra_not(LraCtx *c, LraT *a) { return t_not(&c->s, a); }
LraT *lra_and(LraCtx *c, LraT *a, LraT *b) { return t_and2(&c->s, a, b); }
LraT *lra_or(LraCtx *c, LraT *a, LraT *b) { return t_or2(&c->s, a, b); }
LraT *lra_eq(LraCtx *c, LraT *a, LraT *b) { return t_eq(&c->s, a, b); }
LraT *lra_le(LraCtx *c, LraT *a, LraT *b) { return t_cmp(&c->s, K_LE, a, b); }
LraT *lra_lt(LraCtx *c, LraT *a, LraT *b) { return t_cmp(&c->s, K_LT, a, b); }
LraT *lra_add(LraCtx *c, LraT *a, LraT *b) { return t_add(&c->s, a, b); }
LraT *lra_sub(LraCtx *c, LraT *a, LraT *b) { return t_add(&c->s, a, t_mulc(&c->s, qint(&c->s, -1), b)); }
LraT *lra_mulc(LraCtx *c, DcQ k, LraT *a) { return t_mulc(&c->s, k, a); }
LraT *lra_max(LraCtx *c, LraT *a, LraT *b) { return t_minmax(&c->s, 1, a, b); }
LraT *lra_min(LraCtx *c, LraT *a, LraT *b) { return t_minmax(&c->s, 0, a, b); }
LraT *lra_ite(LraCtx *c, LraT *cond, LraT *a, LraT *b) { return t_ite(&c->s, cond, a, b); }
LraT *lra_tuple(LraCtx *c, LraT **v, int n) { T *t = mk(&c->s, K_TUP, S_TUP, n); memcpy(t->a, v, (size_t)n * sizeof *v); return t; }
int lra_is_rat(const LraT *t) { return t->sort == S_RAT; }
int lra_is_tuple(const LraT *t) { return t->k == K_TUP; }
int lra_width(const LraT *t) { return t->k == K_TUP ? t->n : 0; }
LraT *lra_get(const LraT *t, int i) { return t->k == K_TUP && i >= 0 && i < t->n ? t->a[i] : NULL; }
int lra_ground_bool(const LraT *t, int *b) { if (t->k != K_BOOL) return 0; *b = t->v; return 1; }
int lra_ground_num(const LraT *t, DcQ *q) { if (t->k != K_NUM) return 0; *q = t->q; return 1; }
int lra_ground(const LraT *t) {
    if (t->k == K_NUM || t->k == K_BOOL || t->k == K_SYM) return 1;
    if (t->k != K_TUP) return 0;
    for (int i = 0; i < t->n; i++) if (!lra_ground(t->a[i])) return 0;
    return 1;
}
Sx *lra_value_sx(const LraT *t) {
    if (t->k == K_NUM) return qval(t->q);
    if (t->k == K_BOOL) return sx_sym(t->v ? "True" : "False");
    if (t->k == K_SYM) return sx_sym(t->s);
    if (t->k != K_TUP) return NULL;
    Sx *l = L2("Tuple", NULL);
    for (int i = 0; i < t->n; i++) { Sx *v = lra_value_sx(t->a[i]); if (!v) { sx_free(l); return NULL; } sx_push(l, v); }
    return l;
}
int lra_same(const LraT *a, const LraT *b) {
    if (a->k != b->k) return 0;
    if (a->k == K_NUM) return dc_q_cmp(a->q, b->q) == 0;
    if (a->k == K_BOOL) return a->v == b->v;
    if (a->k == K_SYM) return !strcmp(a->s, b->s);
    if (a->k != K_TUP || a->n != b->n) return 0;
    for (int i = 0; i < a->n; i++) if (!lra_same(a->a[i], b->a[i])) return 0;
    return 1;
}
int lra_decide(LraCtx *c, LraT *F) {
    if (c->s.bad) return -1;
    int r = decide(&c->s, F, c->bv, c->rv);
    c->has_model = r == 1;
    return r;
}
LraT *lra_model_value(LraCtx *c, LraT *t) { return c->has_model ? subst(&c->s, t, c->bv, c->rv) : t; }
LraT *lra_eval_env(LraCtx *c, const Sx *mod, const Sx *x, const char **names, LraT **vals, int nb) {
    St *s = &c->s; const Sx *sv = s->cur; s->cur = mod; Env e = { 0 };
    for (int i = 0; i < nb; i++) bind(s, &e, names[i], vals[i]);
    T *r = eval(s, x, &e); s->cur = sv; return r;
}
LraT *lra_neq(LraCtx *c, LraT *a, LraT *b) {   /* a differs from b; on rationals a disjunction of strict orders */
    if (a->sort == S_RAT && b->sort == S_RAT) return t_or2(&c->s, t_cmp(&c->s, K_LT, a, b), t_cmp(&c->s, K_LT, b, a));
    return t_not(&c->s, t_eq(&c->s, a, b));
}
Sx *lra_model_values(LraCtx *c) {   /* (Values (name value) ..) of the last model, as step 15's witnesses */
    St *s = &c->s; Sx *vals = L2("Values", NULL);
    if (!c->has_model) return vals;
    for (int i = 0; i < s->nrv; i++) { Sx *e = sx_list(); sx_push(e, sx_str(s->rvname[i])); sx_push(e, qval(c->rv[i])); sx_push(vals, e); }
    for (int i = 0; i < s->nbv; i++) { Sx *e = sx_list(); sx_push(e, sx_str(s->bvname[i]));
        sx_push(e, s->bvsym[i] ? sx_sym(s->bvdom[i]->items[1 + c->bv[i]]->text) : sx_sym(c->bv[i] ? "True" : "False")); sx_push(vals, e); }
    return vals;
}
