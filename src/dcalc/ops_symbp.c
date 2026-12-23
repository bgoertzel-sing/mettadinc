/* T-LS-MOTIVATION (worked examples step 21, beyond release only): CheckBlockPartition over real states.
 * (CheckBlockPartition P (Of M) [(Budget (Unrollings k))]) on a machine whose States carrier is (Reach M0 (From s ..))
 * and whose actions have (For $v C) over non-symbol carriers.  C is M0's States carrier, J the
 * Invariant map (true without one), scope I = C and J.  Obligations, each negated and decided by dcalc-lra (ops_lra.h):
 *   Init (ground): every start s is in C and J;   Step a: x in I, p in its carriers, T_a(x,p) not in I  (W03 l.1258-1264)
 *   on I (G l.568-572): Coverage, Disjointness, Constancy of every query on every block, Stability of every action into
 *   the block its Successor names; Membership of each representative (ground).
 * All unsat: Conditional on (TrustedBackend dcalc-lra ..).  A satisfiable one is a counterexample to induction, which
 * may be unreachable and never refutes (W03 l.1262-1264); with a Budget the reachable states are searched breadth first,
 * exactly (rational tuples, duplicates merged by equality), every action and every parameter value, at most k actions:
 * the first violation is Refuted with its run (a shortest one, W04 l.431-432); none is Unknown with the counterexample
 * to induction and the search size (W03 l.1448-1458).  Never sampled.  docs/LS_MOTIVATION.md */
#include "ops_lra.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define BP_MAXA 32      /* action families */
#define BP_MAXP 4       /* parameters per family */
#define BP_MAXV 64      /* values per parameter carrier (ours) */
#define BP_MAXB 32      /* blocks */
#define BP_MAXS 50000   /* reached states (ours: a work limit) */

static Sx *L2(const char *h, Sx *a) { Sx *l = sx_list(); sx_push(l, sx_sym(h)); if (a) sx_push(l, a); return l; }
static Sx *result(const char *status, const char *mn, const char *reason) {
    Sx *l = L2("Result", L2("Status", sx_sym(status)));
    sx_push(l, L2("Binding", L2("Module", sx_sym(mn))));
    if (reason) sx_push(l, L2("Reason", sx_str(reason)));
    return l;
}
static const Sx *kid(const Sx *x, const char *h) {
    if (!x || x->kind != SX_LIST) return NULL;
    for (size_t i = 2; i < x->n; i++) if (sx_head_is(x->items[i], h)) return x->items[i];
    return NULL;
}
static const char *ksym(const Sx *d, const char *h) { const Sx *k = kid(d, h); return k && k->n == 2 && k->items[1]->kind == SX_SYM ? k->items[1]->text : NULL; }
static const char *lhead(const Sx *l) { return l->kind == SX_SYM ? l->text : (l->n && l->items[0]->kind == SX_SYM ? l->items[0]->text : "?"); }

typedef struct { const Sx *ent, *om; const char *label; int np; const char *pv[BP_MAXP], *pc[BP_MAXP]; } BpAct;
typedef struct { const char *name; const Sx *body; const Sx *bmod; const Sx *rep; int succ[BP_MAXA]; } BpBlock;
typedef struct {
    LraCtx *c; const char *mn, *pn, *mach, *cn; const Sx *bp, *bpm, *mm, *cm, *inv;
    int na; BpAct a[BP_MAXA]; int nq; const Sx *qe[BP_MAXA], *qm[BP_MAXA]; int nb; BpBlock b[BP_MAXB];
    int nstart; const Sx *start[8];
    char err[400]; int bad;   /* 1 Unsupported, 2 InvalidInput */
} Bp;
static int bfail(Bp *p, int k, const char *fmt, const char *a, const char *b) { if (!p->bad) { p->bad = k; snprintf(p->err, sizeof p->err, fmt, a ? a : "", b ? b : ""); } return -1; }

/* the block predicate of block i at value x */
static LraT *in_block(Bp *p, int i, LraT *x) {
    const Sx *bd = p->b[i].body; const char *v = bd->items[1]->items[0]->text;
    return lra_eval_env(p->c, p->b[i].bmod, bd->items[2], &v, &x, 1);
}
static LraT *in_scope(Bp *p, LraT *x) {
    LraT *r = lra_member(p->c, p->cm, p->cn, x);
    if (p->inv) r = lra_and(p->c, r, lra_call(p->c, p->bpm, p->inv, NULL, NULL, 0, x));
    return r;
}
static LraT *step(Bp *p, int a, LraT *x, LraT **pv) { return lra_call(p->c, p->a[a].om, p->a[a].ent->items[2], p->a[a].pv, pv, p->a[a].np, x); }
static LraT *observe(Bp *p, int q, LraT *x) { return lra_call(p->c, p->qm[q], p->qe[q]->items[2], NULL, NULL, 0, x); }

static int read_actions(Bp *p, const char *mach, BpAct *A) {
    const Sx *en[64], *om[64]; int n = lra_entries(p->c, mach, "Action", en, om, 64);
    if (lra_bad(p->c)) return -1;
    if (n > BP_MAXA) return bfail(p, 1, "machine %s: more than 32 action families", mach, NULL);
    for (int i = 0; i < n; i++) {
        if (en[i]->n < 3) return bfail(p, 2, "machine %s: a malformed Action entry", mach, NULL);
        A[i].ent = en[i]; A[i].om = om[i]; A[i].label = lhead(en[i]->items[1]); A[i].np = 0;
        for (size_t j = 3; j < en[i]->n; j++) { const Sx *f = en[i]->items[j];
            if (!sx_head_is(f, "For") || f->n != 3 || f->items[1]->kind != SX_SYM || f->items[2]->kind != SX_SYM)
                return bfail(p, 1, "action %s: an Action field other than (For $v C) is not built (ours)", A[i].label, NULL);
            if (A[i].np == BP_MAXP) return bfail(p, 1, "action %s: more than 4 parameters", A[i].label, NULL);
            A[i].pv[A[i].np] = f->items[1]->text; A[i].pc[A[i].np++] = f->items[2]->text; }
    }
    return n;
}
static int read_partition(Bp *p) {
    LraCtx *c = p->c; const Sx *bp = p->bp; const char *on = ksym(bp, "On");
    const Sx *md = lra_decl(c, "Machine", p->mach); const char *st = ksym(md, "States");
    if (!md || !st) return bfail(p, 2, "%s names no machine with a States carrier", p->mach, NULL);
    if (!on) return bfail(p, 2, "BlockPartition %s: (On carrier) missing", p->pn, NULL);
    if (strcmp(on, st)) return bfail(p, 1, "BlockPartition %s is not on the States carrier of machine %s (ours, docs/LS_MOTIVATION.md)", p->pn, p->mach);
    const Sx *cd = lra_decl(c, "Carrier", on), *re = kid(cd, "Reach");
    if (!cd) return bfail(p, 2, "unknown carrier %s", on, NULL);
    if (!re) return bfail(p, 1, "carrier %s is not a (Reach Machine (From ..)) carrier; the symbolic partition check is built for reachable states only (ours, docs/LS_MOTIVATION.md)", on, NULL);
    const Sx *fr = re->n == 3 ? re->items[2] : NULL;
    if (!fr || re->items[1]->kind != SX_SYM || !sx_head_is(fr, "From") || fr->n < 2 || fr->n > 9) return bfail(p, 2, "carrier %s: expected (Reach Machine (From state ..)) with 1 to 8 states", on, NULL);
    const char *m0 = re->items[1]->text; const Sx *m0d = lra_decl(c, "Machine", m0);
    p->cn = ksym(m0d, "States"); if (!p->cn) return bfail(p, 2, "carrier %s: Reach names no machine with a States carrier (%s)", on, m0);
    p->cm = lra_modof(c, m0d); p->bpm = lra_modof(c, bp); p->mm = lra_modof(c, cd);
    for (size_t i = 1; i < fr->n; i++) p->start[p->nstart++] = fr->items[i];
    const Sx *en[64], *om[64];
    if (lra_entries(c, p->mach, "Merge", en, om, 64) > 0 || lra_entries(c, m0, "Merge", en, om, 64) > 0) return bfail(p, 1, "a machine with Merge entries is not built (ours, docs/LS_MOTIVATION.md)", NULL, NULL);
    /* reachability is under M0's actions, stability under M's: the induction covers both only when they are the same entries */
    static BpAct A0[BP_MAXA]; int n0 = read_actions(p, m0, A0); p->na = read_actions(p, p->mach, p->a);
    if (n0 < 0 || p->na < 0) return -1;
    int same = n0 == p->na; for (int i = 0; same && i < n0; i++) same = A0[i].ent == p->a[i].ent;
    if (!same) return bfail(p, 1, "machine %s does not have the same actions as the reached machine %s (ours, docs/LS_MOTIVATION.md)", p->mach, m0);
    p->nq = lra_entries(c, p->mach, "Observe", p->qe, p->qm, BP_MAXA);
    for (int i = 0; i < p->nq; i++) if (p->qe[i]->n < 3) return bfail(p, 2, "machine %s: a malformed Observe entry", p->mach, NULL);
    for (size_t k = 2; k < bp->n; k++) { const Sx *b = bp->items[k];
        if (sx_head_is(b, "On") || sx_head_is(b, "Successor")) continue;
        if (sx_head_is(b, "Invariant")) { if (b->n != 2 || p->inv) return bfail(p, 2, "BlockPartition %s: expected one (Invariant map)", p->pn, NULL); p->inv = b->items[1]; continue; }
        if (!sx_head_is(b, "Block")) return bfail(p, 1, "BlockPartition %s: a field other than On, Block, Successor and Invariant is not built (%s)", p->pn, lhead(b));
        const Sx *bd = b->n == 4 ? b->items[2] : NULL;
        if (!bd || b->items[1]->kind != SX_SYM || !sx_head_is(bd, "Body") || bd->n != 3 || bd->items[1]->kind != SX_LIST || bd->items[1]->n != 1 || bd->items[1]->items[0]->kind != SX_SYM)
            return bfail(p, 2, "BlockPartition %s: expected (Block Name (Body ($x) predicate) representative)", p->pn, NULL);
        if (p->nb == BP_MAXB) return bfail(p, 1, "BlockPartition %s: more than 32 blocks", p->pn, NULL);
        BpBlock *B = &p->b[p->nb++]; B->name = b->items[1]->text; B->body = bd; B->bmod = p->bpm; B->rep = b->items[3];
        for (int a = 0; a < BP_MAXA; a++) B->succ[a] = -1; }
    if (!p->nb) return bfail(p, 2, "BlockPartition %s has no blocks", p->pn, NULL);
    for (int pass = 0; pass < 2; pass++)   /* named actions first; Any covers every action not named for that block */
        for (size_t k = 2; k < bp->n; k++) { const Sx *s = bp->items[k]; int i = -1, j = -1, hit = 0;
            if (!sx_head_is(s, "Successor")) continue;
            if (s->n != 4 || s->items[1]->kind != SX_SYM || s->items[2]->kind != SX_SYM || s->items[3]->kind != SX_SYM) return bfail(p, 2, "BlockPartition %s: expected (Successor action from to)", p->pn, NULL);
            int any = sx_is_sym(s->items[1], "Any"); if (any != pass) continue;
            for (int t = 0; t < p->nb; t++) { if (!strcmp(p->b[t].name, s->items[2]->text)) i = t; if (!strcmp(p->b[t].name, s->items[3]->text)) j = t; }
            if (i < 0 || j < 0) return bfail(p, 2, "BlockPartition %s: a Successor names no block", p->pn, NULL);
            for (int a = 0; a < p->na; a++) if (any ? p->b[i].succ[a] < 0 : !strcmp(p->a[a].label, s->items[1]->text)) { p->b[i].succ[a] = j; hit = 1; }
            if (!any && !hit) return bfail(p, 2, "BlockPartition %s: a Successor names no action (%s)", p->pn, s->items[1]->text); }
    for (int i = 0; i < p->nb; i++) for (int a = 0; a < p->na; a++) if (p->b[i].succ[a] < 0) return bfail(p, 2, "no Successor for block %s under action %s", p->b[i].name, p->a[a].label);
    return 0;
}

/* ---------- the universal obligations ---------- */
typedef struct { int n; char name[256][64]; int res[256]; int cti; Sx *ctival; char limit[200]; } BpObl;
static int run(Bp *p, BpObl *o, const char *nm, LraT *F) {   /* F: the negated obligation */
    LraCtx *c = p->c; if (lra_bad(c)) return -1;
    if (o->n >= 256) return bfail(p, 1, "more than 256 obligations", NULL, NULL);
    int k = o->n++; snprintf(o->name[k], sizeof o->name[k], "%s", nm);
    o->res[k] = lra_decide(c, F);
    if (o->res[k] < 0) {
        if (lra_bad(c) && lra_bad(c) != 3) return -1;
        snprintf(o->limit, sizeof o->limit, "%.199s", lra_err(c)); lra_clear_limit(c); }
    if (o->res[k] == 1 && o->cti < 0) { o->cti = k; o->ctival = lra_model_values(c); }
    return 0;
}
/* a fresh parameter tuple of action a; *dom gets its membership */
static void params(Bp *p, int a, LraT **pv, LraT **dom) {
    for (int i = 0; i < p->a[a].np; i++) {
        pv[i] = lra_fresh(p->c, p->a[a].om, p->a[a].pc[i], p->a[a].pv[i]);
        if (lra_bad(p->c)) return;
        *dom = lra_and(p->c, *dom, lra_member(p->c, p->a[a].om, p->a[a].pc[i], pv[i])); }
}
#define NEWX() (lra_reset_vars(c), lra_fresh(c, p->cm, p->cn, "x"))
static int obligations(Bp *p, BpObl *o) {
    LraCtx *c = p->c; char nm[64]; LraT *pv[BP_MAXP], *x, *d;
    for (int a = 0; a < p->na; a++) {   /* the step: closed under T_a, for every parameter */
        x = NEWX(); if (lra_bad(c)) return -1; d = in_scope(p, x); params(p, a, pv, &d); if (lra_bad(c)) return -1;
        snprintf(nm, sizeof nm, "step %.50s", p->a[a].label);
        if (run(p, o, nm, lra_and(c, d, lra_not(c, in_scope(p, step(p, a, x, pv)))))) return -1; }
    x = NEWX(); if (lra_bad(c)) return -1;
    { LraT *u = lra_bool(c, 0); for (int i = 0; i < p->nb; i++) u = lra_or(c, u, in_block(p, i, x));
      if (run(p, o, "coverage", lra_and(c, in_scope(p, x), lra_not(c, u)))) return -1; }
    for (int i = 0; i < p->nb; i++) for (int j = i + 1; j < p->nb; j++) {
        x = NEWX(); snprintf(nm, sizeof nm, "disjoint %.24s %.24s", p->b[i].name, p->b[j].name);
        if (run(p, o, nm, lra_and(c, in_scope(p, x), lra_and(c, in_block(p, i, x), in_block(p, j, x))))) return -1; }
    for (int i = 0; i < p->nb; i++) for (int q = 0; q < p->nq; q++) {
        x = NEWX(); snprintf(nm, sizeof nm, "constant %.24s %.24s", lhead(p->qe[q]->items[1]), p->b[i].name);
        LraT *r = observe(p, q, lra_eval(c, p->bpm, p->b[i].rep));
        if (run(p, o, nm, lra_and(c, lra_and(c, in_scope(p, x), in_block(p, i, x)), lra_neq(c, observe(p, q, x), r)))) return -1; }
    for (int i = 0; i < p->nb; i++) for (int a = 0; a < p->na; a++) {
        x = NEWX(); d = lra_and(c, in_scope(p, x), in_block(p, i, x)); params(p, a, pv, &d); if (lra_bad(c)) return -1;
        snprintf(nm, sizeof nm, "stable %.24s %.24s", p->a[a].label, p->b[i].name);
        if (run(p, o, nm, lra_and(c, d, lra_not(c, in_block(p, p->b[i].succ[a], step(p, a, x, pv)))))) return -1; }
    return lra_bad(c) ? -1 : 0;
}

/* ---------- the bounded search ---------- */
typedef struct { LraT *v; int parent, act, depth, blk; LraT *pv[BP_MAXP]; } Node;
typedef struct { Node *nd; int n, cap; int *ht, hn; int complete; int viol, vclosed; char what[80]; } Search;
static unsigned long hash_val(const LraT *v) {
    Sx *s = lra_value_sx(v); char *t = s ? sx_print(s) : NULL; unsigned long h = 1469598103934665603UL;
    for (const char *q = t; q && *q; q++) h = (h ^ (unsigned char)*q) * 1099511628211UL;
    free(t); if (s) sx_free(s); return h;
}
/* a ground Bool, or an error */
static int truth(Bp *p, LraT *t) { int b = 0; if (lra_bad(p->c)) return -1; if (!lra_ground_bool(t, &b)) return bfail(p, 1, "the bounded search met a condition that does not evaluate", NULL, NULL); return b; }
/* index of v (added when new); *fresh set when added; -1 on a limit */
static int intern(Bp *p, Search *S, LraT *v, int parent, int act, LraT **pv, int *fresh) {
    unsigned long i = hash_val(v) % (unsigned long)S->hn; *fresh = 0;
    for (; S->ht[i] >= 0; i = (i + 1) % (unsigned long)S->hn) if (lra_same(S->nd[S->ht[i]].v, v)) return S->ht[i];
    if (S->n == S->cap) return bfail(p, 1, "the bounded search reached its limit of 50000 states (ours, docs/LS_MOTIVATION.md)", NULL, NULL);
    Node *N = &S->nd[S->n]; N->v = v; N->parent = parent; N->act = act; N->depth = parent < 0 ? 0 : S->nd[parent].depth + 1; N->blk = -1;
    for (int k = 0; k < BP_MAXP; k++) N->pv[k] = pv && act >= 0 && k < p->a[act].np ? pv[k] : NULL;
    S->ht[i] = S->n; *fresh = 1; return S->n++;
}
/* the obligations of one reached state: carrier, coverage, disjointness, constancy.  1 violated, 0 fine, -1 error */
static int check_state(Bp *p, Search *S, int k) {
    LraCtx *c = p->c; Node *N = &S->nd[k];
    int m = truth(p, lra_member(c, p->cm, p->cn, N->v)); if (m < 0) return -1;
    if (!m) { S->viol = k; S->vclosed = 1; snprintf(S->what, sizeof S->what, "closed"); return 1; }
    for (int i = 0; i < p->nb; i++) { int b = truth(p, in_block(p, i, N->v)); if (b < 0) return -1;
        if (b && N->blk >= 0) { S->viol = k; snprintf(S->what, sizeof S->what, "disjoint %.24s %.24s", p->b[N->blk].name, p->b[i].name); return 1; }
        if (b) N->blk = i; }
    if (N->blk < 0) { S->viol = k; snprintf(S->what, sizeof S->what, "coverage"); return 1; }
    for (int q = 0; q < p->nq; q++) {
        int e = truth(p, lra_eq(c, observe(p, q, N->v), observe(p, q, lra_eval(c, p->bpm, p->b[N->blk].rep)))); if (e < 0) return -1;
        if (!e) { S->viol = k; snprintf(S->what, sizeof S->what, "constant %.24s %.24s", lhead(p->qe[q]->items[1]), p->b[N->blk].name); return 1; } }
    return 0;
}
/* every member of a parameter carrier: ask for a member, exclude it, ask again.  Exact, at most BP_MAXV values (ours) */
static int members(Bp *p, int a, int j, LraT **out) {
    LraCtx *c = p->c; int n = 0;
    lra_reset_vars(c); LraT *v = lra_fresh(c, p->a[a].om, p->a[a].pc[j], p->a[a].pv[j]);
    if (lra_bad(c)) return -1;
    LraT *F = lra_member(c, p->a[a].om, p->a[a].pc[j], v);
    for (;;) { int r = lra_decide(c, F);
        if (r == 0) return n;
        if (r < 0) return bfail(p, 1, "the values of parameter carrier %s were not decided", p->a[a].pc[j], NULL);
        if (n == BP_MAXV) return bfail(p, 1, "the bounded search needs a parameter carrier with at most 64 values; %s has more (ours, docs/LS_MOTIVATION.md)", p->a[a].pc[j], NULL);
        out[n] = lra_model_value(c, v); F = lra_and(c, F, lra_neq(c, v, out[n])); n++; }
}
static int search(Bp *p, Search *S, long budget) {
    LraCtx *c = p->c; static LraT *val[BP_MAXA][BP_MAXP][BP_MAXV]; int nv[BP_MAXA][BP_MAXP], fresh, r;
    S->cap = BP_MAXS; S->hn = 4 * BP_MAXS + 7; S->viol = -1; S->nd = calloc((size_t)S->cap, sizeof *S->nd); S->ht = malloc((size_t)S->hn * sizeof *S->ht);
    if (!S->nd || !S->ht) return bfail(p, 1, "out of memory", NULL, NULL);
    for (int i = 0; i < S->hn; i++) S->ht[i] = -1;
    for (int a = 0; a < p->na; a++) for (int j = 0; j < p->a[a].np; j++) if ((nv[a][j] = members(p, a, j, val[a][j])) < 0) return -1;
    for (int i = 0; i < p->nstart; i++) { int k = intern(p, S, lra_eval(c, p->mm, p->start[i]), -1, -1, NULL, &fresh); if (k < 0) return -1;
        if (fresh && (r = check_state(p, S, k))) return r; }
    S->complete = 1;
    for (int k = 0; k < S->n; k++) {   /* breadth first: nodes are in order of depth */
        if (S->nd[k].depth >= budget) { S->complete = 0; break; }
        for (int a = 0; a < p->na; a++) { int ix[BP_MAXP] = { 0 }, np = p->a[a].np, empty = 0;
            for (int j = 0; j < np; j++) if (!nv[a][j]) empty = 1;
            while (!empty) { LraT *pv[BP_MAXP]; for (int j = 0; j < np; j++) pv[j] = val[a][j][ix[j]];
                LraT *y = step(p, a, S->nd[k].v, pv); if (lra_bad(c)) return -1;
                if (!lra_ground(y)) return bfail(p, 1, "action %s does not evaluate on a reached state", p->a[a].label, NULL);
                int t = intern(p, S, y, k, a, pv, &fresh); if (t < 0) return -1;
                if (fresh && (r = check_state(p, S, t))) return r;
                if (S->nd[t].blk != p->b[S->nd[k].blk].succ[a]) {   /* the action leaves the block its Successor names: a run of depth+1 actions */
                    if (!fresh) { if (S->n == S->cap) return bfail(p, 1, "the bounded search reached its limit of 50000 states (ours)", NULL, NULL);
                        Node *N = &S->nd[S->n]; *N = S->nd[t]; N->parent = k; N->act = a; N->depth = S->nd[k].depth + 1;
                        for (int j = 0; j < np; j++) N->pv[j] = pv[j];
                        t = S->n++; }
                    S->viol = t; snprintf(S->what, sizeof S->what, "stable %.24s %.24s", p->a[a].label, p->b[S->nd[k].blk].name); return 1; }
                int j = 0; while (j < np && ++ix[j] == nv[a][j]) ix[j++] = 0;
                if (j == np) break; } } }
    return 0;
}

/* ---------- the request ---------- */
static Sx *num_sx(long v) { char b[32]; snprintf(b, sizeof b, "%ld", v); return sx_sym(b); }
static Sx *run_sx(Bp *p, Search *S, int k) {   /* (Run (Path a1 ..) (States s0 ..)) of node k */
    int n = 0, *idx = malloc((size_t)(S->n + 1) * sizeof *idx); for (int i = k; i >= 0; i = S->nd[i].parent) idx[n++] = i;
    Sx *pa = L2("Path", NULL), *st = L2("States", NULL);
    for (int i = n - 1; i >= 0; i--) { Node *N = &S->nd[idx[i]]; Sx *v = lra_value_sx(N->v); sx_push(st, v ? v : sx_sym("?"));
        if (N->parent < 0) continue;
        if (!p->a[N->act].np) { sx_push(pa, sx_sym(p->a[N->act].label)); continue; }
        Sx *l = L2(p->a[N->act].label, NULL); for (int j = 0; j < p->a[N->act].np; j++) { Sx *w = lra_value_sx(N->pv[j]); sx_push(l, w ? w : sx_sym("?")); } sx_push(pa, l); }
    free(idx); Sx *r = L2("Run", pa); sx_push(r, st); return r;
}
static Sx *partition(Bp *p, long budget) {
    LraCtx *c = p->c; char r[600]; static BpObl o; static Search S; memset(&o, 0, sizeof o); memset(&S, 0, sizeof S); o.cti = -1; S.viol = -1;
    Sx *res = NULL; int initbad = 0, member = -1, unreached = -1, searched = 0, unk = 0;
    if (read_partition(p) || lra_bad(c)) goto bad;
    for (int i = 0; i < p->nstart; i++) {   /* init: ground, by evaluation */
        LraT *s = lra_eval(c, p->mm, p->start[i]); if (lra_bad(c)) goto bad;
        if (!lra_ground(s)) { bfail(p, 1, "carrier of %s: a From state is not a ground value", p->mach, NULL); goto bad; }
        int m = truth(p, lra_member(c, p->cm, p->cn, s)); if (m < 0) goto bad;
        if (!m) { bfail(p, 2, "a From state is outside the carrier %s", p->cn, NULL); goto bad; }
        m = truth(p, in_scope(p, s)); if (m < 0) goto bad;
        if (!m) initbad = 1; }
    for (int i = 0; i < p->nb && member < 0; i++) {   /* membership: ground */
        LraT *v = lra_eval(c, p->bpm, p->b[i].rep); if (lra_bad(c)) goto bad;
        if (!lra_ground(v)) { bfail(p, 2, "the representative of block %s is not a ground value", p->b[i].name, NULL); goto bad; }
        int m = truth(p, lra_and(c, lra_member(c, p->cm, p->cn, v), in_block(p, i, v))); if (m < 0) goto bad;
        if (!m) { member = i; break; }
        int st = 0; for (int k = 0; k < p->nstart; k++) if (lra_same(v, lra_eval(c, p->mm, p->start[k]))) st = 1;
        if (!st && unreached < 0) unreached = i; }
    if (member < 0) {
        if (obligations(p, &o)) goto bad;
        for (int i = 0; i < o.n; i++) if (o.res[i] < 0) unk = 1;
        if ((initbad || o.cti >= 0 || unk || unreached >= 0) && budget >= 0) {
            searched = 1; if (search(p, &S, budget) < 0) goto bad;
            unreached = -1;
            for (int i = 0; i < p->nb && S.viol < 0; i++) { LraT *v = lra_eval(c, p->bpm, p->b[i].rep); int f = 0;
                for (int k = 0; k < S.n && !f; k++) f = lra_same(S.nd[k].v, v);
                if (!f && unreached < 0) unreached = i; } } }
    const char *st = member >= 0 ? "Refuted" : S.viol >= 0 ? (S.vclosed ? "InvalidInput" : "Refuted") : initbad || o.cti >= 0 || unk || unreached >= 0 ? "Unknown" : "Conditional";
    res = result(st, p->mn, NULL); Sx *b = sx_find(res, "Binding", 1);
    sx_push(b, L2("Subject", sx_sym(p->pn))); sx_push(b, L2("Machine", sx_sym(p->mach)));
    sx_push(b, L2("Request", sx_sym("CheckBlockPartition"))); sx_push(b, L2("Method", sx_sym("SymbolicInduction")));
    { Sx *ob = L2("Obligations", NULL), *e = sx_list(); sx_push(e, sx_str("init")); sx_push(e, sx_sym(initbad ? "False" : "True")); sx_push(ob, e);
      e = sx_list(); sx_push(e, sx_str("membership")); sx_push(e, sx_sym(member >= 0 ? "False" : "True")); sx_push(ob, e);
      for (int i = 0; i < o.n; i++) { e = sx_list(); sx_push(e, sx_str(o.name[i])); sx_push(e, sx_sym(o.res[i] == 0 ? "Unsat" : o.res[i] == 1 ? "Sat" : "Unknown")); sx_push(ob, e); }
      sx_push(res, ob); }
    if (o.cti >= 0) { Sx *ct = L2("CounterexampleToInduction", L2("Obligation", sx_str(o.name[o.cti]))); sx_push(ct, o.ctival); o.ctival = NULL; sx_push(res, ct); }
    if (searched) { Sx *se = L2("Search", L2("Unrollings", num_sx(budget))); sx_push(se, L2("Configurations", num_sx(S.n)));
        if (S.viol < 0) sx_push(se, L2("Complete", sx_sym(S.complete ? "True" : "False")));
        sx_push(res, se); }
    if (member >= 0) {
        Sx *w = L2("Witness", L2("Obligation", sx_str("membership"))); sx_push(w, L2("Block", sx_sym(p->b[member].name)));
        Sx *v = lra_value_sx(lra_eval(c, p->bpm, p->b[member].rep)); sx_push(w, L2("Representative", v ? v : sx_sym("?"))); sx_push(res, w);
        snprintf(r, sizeof r, "the representative of block %s is outside the block or the carrier", p->b[member].name);
    } else if (S.viol >= 0) {
        Sx *w = L2("Witness", L2("Obligation", sx_str(S.what))); sx_push(w, run_sx(p, &S, S.viol)); sx_push(res, w);
        snprintf(r, sizeof r, "a reachable run of %d actions violates %s; found by exact breadth-first search from the start, every state computed by evaluation", S.nd[S.viol].depth, S.what);
    } else if (!strcmp(st, "Conditional")) {
        Sx *a = L2("Assumptions", NULL), *tb = L2("TrustedBackend", sx_sym("dcalc-lra"));
        sx_push(tb, sx_sym("stats-1")); sx_push(tb, sx_sym("FourierMotzkin")); sx_push(a, tb); sx_push(res, a);
        snprintf(r, sizeof r, "%d obligations over every real state of the invariant, each negation unsatisfiable by dcalc-lra (exact Fourier-Motzkin, not proof-checked)", o.n);
    } else if (unreached >= 0 && !initbad && o.cti < 0 && !unk)
        snprintf(r, sizeof r, "the representative of block %s was not shown reachable%s", p->b[unreached].name, searched ? " within the budget" : " (no Budget was given for a search)");
    else snprintf(r, sizeof r, "the induction fails (%s) and does not refute: the state may be unreachable; %s%s%s", o.cti >= 0 ? o.name[o.cti] : initbad ? "init" : "an undecided obligation",
                  searched ? "no reachable violation within the budget" : "no Budget was given for a search", o.limit[0] ? "; limit: " : "", o.limit);
    if (member >= 0 || S.viol >= 0 || !strcmp(st, "Conditional")) {
        int cond = !strcmp(st, "Conditional"); Sx *as = L2("Assurance", L2("Ground", sx_sym(cond ? "TrustedBackend" : "Witness")));
        sx_push(as, L2("Replayed", sx_sym(cond ? "False" : "True"))); sx_push(res, as); }
    sx_push(res, L2("Reason", sx_str(r)));
    goto out;
bad:
    if (p->bad) snprintf(r, sizeof r, "symbolic CheckBlockPartition: %s", p->err); else snprintf(r, sizeof r, "symbolic CheckBlockPartition: %s", lra_err(c));
    { int k = p->bad ? p->bad : lra_bad(c); res = result(k == 2 ? "InvalidInput" : k == 3 ? "Unknown" : "Unsupported", p->mn, r); }
out:
    if (o.ctival) sx_free(o.ctival);
    free(S.nd); free(S.ht);
    return res;
}
Sx *dc_req_sym_partition(const Sx *all, const Sx *mod, const char *mn, const Sx *req) {
    const char *bad = "CheckBlockPartition: expected (CheckBlockPartition Partition (Of Machine)) and optionally (Budget (Unrollings k))"; long budget = -1;
    if ((req->n != 3 && req->n != 4) || req->items[1]->kind != SX_SYM || !sx_head_is(req->items[2], "Of") || req->items[2]->n != 2 || req->items[2]->items[1]->kind != SX_SYM) return result("InvalidInput", mn, bad);
    if (req->n == 4) { const Sx *b = req->items[3], *u = sx_head_is(b, "Budget") && b->n == 2 ? b->items[1] : NULL; DcQ q;
        if (!u) return result("InvalidInput", mn, bad);
        if (!sx_head_is(u, "Unrollings") || u->n != 2 || u->items[1]->kind != SX_SYM || dc_q_parse(u->items[1]->text, &q) || q.b || q.d != 1 || q.n < 0 || q.n > 1000000)
            return result("Unsupported", mn, "CheckBlockPartition: only (Budget (Unrollings k)) is supported by the symbolic engine");
        budget = (long)q.n; }
    LraCtx *c = lra_new(all, mod); Bp *p = calloc(1, sizeof *p); Sx *res;
    if (!c || !p) { lra_free(c); free(p); return result("Unsupported", mn, "CheckBlockPartition: out of memory"); }
    p->c = c; p->mn = mn; p->pn = req->items[1]->text; p->mach = req->items[2]->items[1]->text; p->bp = lra_decl(c, "BlockPartition", p->pn);
    if (!p->bp) res = result("InvalidInput", mn, "CheckBlockPartition: the request names no BlockPartition");
    else res = partition(p, budget);
    lra_free(c); free(p); return res;
}
