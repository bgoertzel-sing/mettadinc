/* T-TABLE-SYMREQ (ours, beyond release; worked examples step 10): CheckBlockPartition on the table engine.
 *
 * In a module without (Carriers Symbolic) the four partition obligations the symbolic engine discharges with BDDs
 * (ops_sym.c sym_check_partition: Coverage, Disjointness, Membership of each representative, Constancy of every
 * observation on a block, Stability of every action into the block its Successor names) are checked here by exact
 * enumeration of the (On carrier), element by element.  Nothing here calls the symbolic engine.
 *   states: the carrier as the table engine enumerated it (m->car); when the table engine did not admit it and it is
 *           a (Reach M (From e ..)) carrier, its exact reachable set, by breadth-first search under M's actions
 *           (at most TBP_MAXS states, else Unsupported; never truncated or sampled);
 *   ports:  an action or observation by its table when the machine was tabulated; otherwise the declared map, read
 *           by dc_eval_map_at_logic (the WX-MAPCALL reading with the Crisp logic: If/Eq/And/Or/Not, NatArith as opted in);
 *   blocks: the (Body ($x) predicate) read by dc_eval_pred_at.
 * A value this engine cannot compute is Unsupported with the reason.  The first failure is reported in obligation
 * order (as ops_sym.c), at the first state in enumeration order; a refutation is replayed on its witness alone, a
 * Checked result by a second full pass that must give the same block for every state.
 * Only the claim's Literal equality is checked: in a Graded module the path runs only when no port of the machine
 * carries (Values Tol), so every observation is compared exactly, as in a Crisp module. */
#include "ops_internal.h"
#include "ops_run.h"
#include "api.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define TBP_MAXB 64
#define TBP_MAXP 16
#define TBP_MAXS 4096   /* the bound of an enumerated Product carrier (model.h DC_BV_TABLE_MAX_BITS) */

typedef struct { const char *label, *map; int mi; } TbpPort;   /* mi: tabulated map index, -1 read by dc_eval_map_at_logic */

typedef struct {
    const DcModule *m;
    const Sx **st; size_t n; Sx **own; size_t nown;   /* the states; own: values this file allocated (freed at the end) */
    TbpPort obs[TBP_MAXP], act[TBP_MAXP]; int nobs, nact;
    const char *bn[TBP_MAXB]; const Sx *bd[TBP_MAXB]; const Sx *rep[TBP_MAXB]; int nb;
    int succ[TBP_MAXB][TBP_MAXP];
    char why[400];
} Tbp;

static const Sx *src_decl(const DcModule *m, const char *head, const char *nm) {
    const Sx *s = m->source;
    for (size_t i = 2; s && s->kind == SX_LIST && i < s->n; i++) {
        const Sx *d = s->items[i];
        if (sx_head_is(d, head) && d->n >= 2 && d->items[1]->kind == SX_SYM && !strcmp(d->items[1]->text, nm)) return d;
    }
    return NULL;
}
static const Sx *field_of(const Sx *d, const char *h) { for (size_t i = 2; i < d->n; i++) if (sx_head_is(d->items[i], h)) return d->items[i]; return NULL; }
static void own(Tbp *t, Sx *v) { Sx **o = realloc(t->own, (t->nown + 1) * sizeof *o); if (o) { t->own = o; t->own[t->nown++] = v; } else sx_free(v); }

/* the value of port p at x (borrowed or owned by t), NULL with t->why set when it has none */
static const Sx *papply(Tbp *t, const TbpPort *p, const Sx *x) {
    const DcModule *m = t->m;
    if (p->mi >= 0) {
        const DcMap *mp = &m->map[p->mi]; int i = dc_carrier_index(&m->car[mp->from], x);
        if (i >= 0 && mp->table && mp->table[i] >= 0 && (size_t)mp->table[i] < m->car[mp->to].n) return m->car[mp->to].elems[mp->table[i]];
    }
    Sx *v = NULL; char w[300]; int rc = dc_eval_map_at_logic(m, p->map, x, &v, w, sizeof w);
    if (rc == 1 && v) { own(t, v); return v; }
    char *xs = sx_print(x);
    snprintf(t->why, sizeof t->why, "%s %s (map %s) has no value at %s%s%s", p >= t->obs && p < t->obs + TBP_MAXP ? "observation" : "action",
             p->label, p->map, xs, w[0] ? ": " : "", w);
    free(xs); sx_free(v); return NULL;
}
/* block membership of x: 1/0, or -1 (t->why set) when the predicate has no Bool value */
static int inb(Tbp *t, int b, const Sx *x) {
    int v = 0; char w[300]; int rc = dc_eval_pred_at(t->m, t->bd[b], x, &v, w, sizeof w);
    if (rc == 1) return v;
    char *xs = sx_print(x);
    snprintf(t->why, sizeof t->why, "block %s: the predicate has no Bool value at %s%s%s", t->bn[b], xs, w[0] ? ": " : "", w);
    free(xs); return -1;
}

/* a representative or a Reach start: a Const name names its value.  On a (BitVector w) carrier (bvw = w > 0), whose
 * table elements are the words #b<w digits> (model.c T-BVTABLE), a decimal literal k < 2^w is the word of value k, as
 * the symbolic engine reads a representative (ops_sym.c lit_of) and doc03's reference evaluator enumerates
 * (BitVector n) (All) as range(2^n) (ours: the table engine had no reading of a numeral on such a carrier). */
static const Sx *rep_value(Tbp *t, int bvw, const Sx *r) {
    if (r->kind == SX_SYM) { const Sx *d = src_decl(t->m, "Const", r->text); if (d && d->n == 4) r = d->items[3]; }
    if (bvw > 0 && bvw < 64 && r->kind == SX_SYM && r->text[0] && strspn(r->text, "0123456789") == strlen(r->text) && strlen(r->text) < 20) {
        unsigned long long k = strtoull(r->text, NULL, 10);
        if (k >> bvw) return r;
        char b[72]; b[0] = '#'; b[1] = 'b';
        for (int i = 0; i < bvw; i++) b[2 + i] = (k >> (bvw - 1 - i)) & 1 ? '1' : '0';
        b[2 + bvw] = 0; Sx *v = sx_sym(b); own(t, v); return v;
    }
    return r;
}
static int decl_bvw(const DcModule *m, const char *cn) {   /* w of a carrier declared (Of (BitVector w)), else 0 */
    int ci = dc_find_carrier(m, cn); if (ci >= 0) return m->car[ci].bvw;
    const Sx *d = src_decl(m, "Carrier", cn), *of = d ? field_of(d, "Of") : NULL;
    if (of && of->n == 2 && sx_head_is(of->items[1], "BitVector") && of->items[1]->n == 2 && of->items[1]->items[1]->kind == SX_SYM)
        return atoi(of->items[1]->items[1]->text);
    return 0;
}

/* the ports of machine mn, from its table when the table engine admitted it, else from its declaration
 * (Like: all ports of the named machine; ActionsOf: its actions).  0 ok; -2 outside this path (t->why); -1 invalid (t->why) */
static int add_port(Tbp *t, int obs, const char *label, const char *map, int mi) {
    TbpPort *P = obs ? t->obs : t->act; int *n = obs ? &t->nobs : &t->nact;
    for (int i = 0; i < *n; i++) if (!strcmp(P[i].label, label)) return 0;   /* a port given twice (Like, then the own field) keeps the first */
    if (*n == TBP_MAXP) { snprintf(t->why, sizeof t->why, "more than %d %s ports", TBP_MAXP, obs ? "observation" : "action"); return -2; }
    P[*n].label = label; P[*n].map = map; P[*n].mi = mi; (*n)++; return 0;
}
static int tbp_ports(Tbp *t, const char *mn, int wobs, int wact, int depth) {
    const DcModule *m = t->m; int mi = dc_find_machine(m, mn);
    if (depth > 8) { snprintf(t->why, sizeof t->why, "machine %s: Like/ActionsOf nested deeper than 8", mn); return -1; }
    if (mi >= 0) {
        const DcMachine *M = &m->mach[mi];
        if (M->graded_obs || M->bagged || M->nmerge) { snprintf(t->why, sizeof t->why, "machine %s has a graded, bagged or merged port, outside the deterministic table fragment", mn); return -2; }
        for (size_t i = 0; wobs && i < M->nobs; i++) if (add_port(t, 1, M->obs[i].label, m->map[M->obs[i].map].name, M->obs[i].map)) return -2;
        for (size_t i = 0; wact && i < M->nact; i++) if (add_port(t, 0, M->act[i].label, m->map[M->act[i].map].name, M->act[i].map)) return -2;
        return 0;
    }
    const Sx *d = src_decl(m, "Machine", mn);
    if (!d) { snprintf(t->why, sizeof t->why, "%s names no machine", mn); return -1; }
    for (size_t i = 2; i < d->n; i++) {
        const Sx *f = d->items[i]; const char *h = f->kind == SX_LIST && f->n && f->items[0]->kind == SX_SYM ? f->items[0]->text : "?";
        if (!strcmp(h, "States")) continue;
        if ((!strcmp(h, "Observe") || !strcmp(h, "Action")) && f->n == 3 && f->items[1]->kind == SX_SYM && f->items[2]->kind == SX_SYM) {
            int o = !strcmp(h, "Observe");
            if ((o ? wobs : wact) && add_port(t, o, f->items[1]->text, f->items[2]->text, dc_find_map(m, f->items[2]->text))) return -2;
            continue;
        }
        if ((!strcmp(h, "Like") || !strcmp(h, "ActionsOf")) && f->n == 2 && f->items[1]->kind == SX_SYM) {
            int r = tbp_ports(t, f->items[1]->text, !strcmp(h, "Like") ? wobs : 0, wact, depth + 1); if (r) return r;
            continue;
        }
        snprintf(t->why, sizeof t->why, "machine %s: field %s is outside the deterministic table fragment", mn, h); return -2;
    }
    return 0;
}

/* exact reachable set of a (Reach M (From e ..)) carrier: 0 ok (t->st, t->n), -2 Unsupported (t->why) */
static int tbp_reach(Tbp *t, const char *cn, const Sx *rc) {
    if (rc->n != 3 || rc->items[1]->kind != SX_SYM || !sx_head_is(rc->items[2], "From") || rc->items[2]->n < 2)
        { snprintf(t->why, sizeof t->why, "carrier %s: expected (Reach Machine (From e ..))", cn); return -2; }
    Tbp r; memset(&r, 0, sizeof r); r.m = t->m;
    int pr = tbp_ports(&r, rc->items[1]->text, 0, 1, 0);
    if (pr) { snprintf(t->why, sizeof t->why, "carrier %s: %.300s", cn, r.why); free(r.own); return -2; }
    enum { HS = 4 * TBP_MAXS * 2 }; char **hs = calloc(HS, sizeof *hs); const Sx **st = malloc((TBP_MAXS + 1) * sizeof *st); size_t n = 0; int rc2 = 0;
    if (!hs || !st) { snprintf(t->why, sizeof t->why, "out of memory"); rc2 = -2; goto done; }
#define TBP_ADD(x) do { char *ps = sx_print(x); unsigned long hh = 5381; for (char *q = ps; *q; q++) hh = hh * 33 + (unsigned char)*q; \
        size_t s0 = hh % HS; while (hs[s0] && strcmp(hs[s0], ps)) s0 = (s0 + 1) % HS; \
        if (hs[s0]) free(ps); else if (n == TBP_MAXS) { free(ps); snprintf(t->why, sizeof t->why, "carrier %s: the reachable set exceeds %d states; the table engine enumerates no more and never truncates", cn, TBP_MAXS); rc2 = -2; goto done; } \
        else { hs[s0] = ps; st[n++] = (x); } } while (0)
    for (size_t k = 1; k < rc->items[2]->n; k++) { const Sx *x = rep_value(t, decl_bvw(t->m, cn), rc->items[2]->items[k]); TBP_ADD(x); }
    for (size_t k = 0; k < n; k++) for (int a = 0; a < r.nact; a++) {
        const Sx *y = papply(&r, &r.act[a], st[k]);
        if (!y) { snprintf(t->why, sizeof t->why, "carrier %s: %.300s", cn, r.why); rc2 = -2; goto done; }
        TBP_ADD(y);
    }
#undef TBP_ADD
done:
    if (hs) { for (size_t i = 0; i < HS; i++) free(hs[i]); free(hs); }
    /* the values the reach machine computed stay alive with t */
    for (size_t i = 0; i < r.nown; i++) own(t, r.own[i]);
    free(r.own);
    if (rc2) { free(st); return rc2; }
    t->st = st; t->n = n; return 0;
}

typedef struct { const char *obl; const Sx *wit; char what[400]; } TbpFail;

/* one full pass: 1 holds (cls[k] = block of state k), 0 fails (f set), -1 no value (t->why) */
static int tbp_pass(Tbp *t, int *cls, TbpFail *f) {
    size_t n = t->n; char *in = calloc(n * (size_t)t->nb + 1, 1);
    if (!in) { snprintf(t->why, sizeof t->why, "out of memory"); return -1; }
    int rc = 1; char *xs = NULL;
#define TFAIL(o, x, ...) do { f->obl = o; f->wit = (x); xs = sx_print(x); snprintf(f->what, sizeof f->what, __VA_ARGS__); rc = 0; goto done; } while (0)
#define XS(x) (free(xs), xs = sx_print(x))
    for (size_t k = 0; k < n; k++) for (int b = 0; b < t->nb; b++) {
        int v = inb(t, b, t->st[k]); if (v < 0) { rc = -1; goto done; } in[k * t->nb + b] = (char)v;
    }
    for (size_t k = 0; k < n; k++) {   /* Coverage */
        int c = -1; for (int b = 0; b < t->nb && c < 0; b++) if (in[k * t->nb + b]) c = b;
        cls[k] = c;
        if (c < 0) TFAIL("Coverage", t->st[k], "state %s is in no block", XS(t->st[k]));
    }
    for (size_t k = 0; k < n; k++) for (int b = cls[k] + 1; b < t->nb; b++)   /* Disjointness */
        if (in[k * t->nb + b]) TFAIL("Disjointness", t->st[k], "state %s is in blocks %s and %s", XS(t->st[k]), t->bn[cls[k]], t->bn[b]);
    for (int b = 0; b < t->nb; b++) {   /* Membership */
        size_t k = 0; while (k < n && !sx_equal(t->st[k], t->rep[b])) k++;
        if (k == n || !in[k * t->nb + b]) TFAIL("Membership", t->rep[b], "representative %s of block %s is outside %s", XS(t->rep[b]), t->bn[b], k == n ? "the scope" : "the block");
    }
    for (int p = 0; p < t->nobs; p++) for (size_t k = 0; k < n; k++) {   /* Constancy */
        const Sx *o = papply(t, &t->obs[p], t->st[k]), *orp = o ? papply(t, &t->obs[p], t->rep[cls[k]]) : NULL;
        if (!o || !orp) { rc = -1; goto done; }
        if (!sx_equal(o, orp)) TFAIL("Constancy", t->st[k], "observation %s at state %s differs from the representative of block %s", t->obs[p].label, XS(t->st[k]), t->bn[cls[k]]);
    }
    for (size_t k = 0; k < n; k++) for (int a = 0; a < t->nact; a++) {   /* Stability (element-major: the order of the states) */
        const Sx *y = papply(t, &t->act[a], t->st[k]); int j = t->succ[cls[k]][a];
        if (!y) { rc = -1; goto done; }
        int v = inb(t, j, y); if (v < 0) { rc = -1; goto done; }
        if (!v) TFAIL("Stability", t->st[k], "action %s takes state %s of block %s outside block %s", t->act[a].label, XS(t->st[k]), t->bn[cls[k]], t->bn[j]);
    }
#undef TFAIL
#undef XS
done:
    free(xs); free(in); return rc;
}

/* replay a refutation on its witness alone: 1 when the named obligation fails there */
static int tbp_replay(Tbp *t, const TbpFail *f) {
    const Sx *x = f->wit; int v, c = -1, c2 = -1;
    if (!strcmp(f->obl, "Membership")) {
        for (int b = 0; b < t->nb; b++) if (sx_equal(t->rep[b], x)) {
            size_t k = 0; while (k < t->n && !sx_equal(t->st[k], x)) k++;
            if (k == t->n || inb(t, b, x) == 0) return 1;
        }
        return 0;
    }
    for (int b = 0; b < t->nb; b++) { if ((v = inb(t, b, x)) < 0) return 0; if (v) { if (c < 0) c = b; else if (c2 < 0) c2 = b; } }
    if (!strcmp(f->obl, "Coverage")) return c < 0;
    if (!strcmp(f->obl, "Disjointness")) return c2 >= 0;
    if (c < 0) return 0;
    if (!strcmp(f->obl, "Constancy")) {
        for (int p = 0; p < t->nobs; p++) { const Sx *o = papply(t, &t->obs[p], x), *r = papply(t, &t->obs[p], t->rep[c]); if (o && r && !sx_equal(o, r)) return 1; }
        return 0;
    }
    for (int a = 0; a < t->nact; a++) { const Sx *y = papply(t, &t->act[a], x); if (y && inb(t, t->succ[c][a], y) == 0) return 1; }
    return 0;
}

Sx *dc_req_table_partition(DcRun *r, const Sx *q) {
    DcModule *m = r->m; const Sx *of = q->n >= 3 ? q->items[2] : NULL;
    if (q->n == 4) return dc_unsupported(m, "CheckBlockPartition: (Budget ..) bounds the symbolic search; the table engine checks the whole carrier and takes no budget");
    if (q->n != 3 || q->items[1]->kind != SX_SYM || !sx_head_is(of, "Of") || of->n != 2 || of->items[1]->kind != SX_SYM)
        return dc_invalid(m, "CheckBlockPartition: expected (CheckBlockPartition Partition (Of Machine))");
    const char *pn = q->items[1]->text, *mn = of->items[1]->text;
    const Sx *bp = src_decl(m, "BlockPartition", pn);
    if (!bp) return dc_invalid(m, "CheckBlockPartition: %s names no BlockPartition", pn);
    const Sx *on = field_of(bp, "On");
    if (!on || on->n != 2 || on->items[1]->kind != SX_SYM) return dc_invalid(m, "BlockPartition %s: (On carrier) missing", pn);
    if (field_of(bp, "Invariant")) return dc_unsupported(m, "BlockPartition %s: (Invariant ..) scopes the symbolic induction; the table engine reads the enumerated carrier only", pn);
    const char *cn = on->items[1]->text;
    Tbp *t = calloc(1, sizeof *t); if (!t) return dc_unsupported(m, "CheckBlockPartition: out of memory");
    t->m = m; Sx *res = NULL; int *cls = NULL, *cls2 = NULL;
    for (int i = 0; i < TBP_MAXB; i++) for (int a = 0; a < TBP_MAXP; a++) t->succ[i][a] = -1;
    { int pr = tbp_ports(t, mn, 1, 1, 0);
      if (pr) { res = pr == -1 ? dc_invalid(m, "CheckBlockPartition: %s", t->why) : dc_unsupported(m, "CheckBlockPartition: %s", t->why); goto out; } }
    {   /* the states: the enumerated carrier, else the exact reachable set of a Reach carrier */
        int ci = dc_find_carrier(m, cn); const Sx *cd = ci < 0 ? src_decl(m, "Carrier", cn) : NULL, *rc = cd ? field_of(cd, "Reach") : NULL;
        if (ci >= 0) {
            t->n = m->car[ci].n; t->st = malloc((t->n + 1) * sizeof *t->st);
            if (!t->st) { res = dc_unsupported(m, "CheckBlockPartition: out of memory"); goto out; }
            for (size_t k = 0; k < t->n; k++) t->st[k] = m->car[ci].elems[k];
        } else if (rc) {
            if (tbp_reach(t, cn, rc)) { res = dc_unsupported(m, "CheckBlockPartition: %s", t->why); goto out; }
        } else if (cd) {
            const char *sw = dc_is_skipped(m, cn) ? dc_skip_why(m, cn) : NULL;
            res = dc_unsupported(m, "CheckBlockPartition: carrier %s is not enumerated by the table engine%s%s", cn,
                                 sw && *sw ? ": " : " (not a Reach carrier, so this path has no states to read)", sw && *sw ? sw : ""); goto out;
        } else { res = dc_invalid(m, "BlockPartition %s: carrier %s is not declared", pn, cn); goto out; }
    }
    for (size_t k = 2; k < bp->n; k++) {
        const Sx *b = bp->items[k];
        if (!sx_head_is(b, "Block")) continue;
        if (t->nb == TBP_MAXB) { res = dc_unsupported(m, "BlockPartition %s: more than %d blocks", pn, TBP_MAXB); goto out; }
        if (b->n != 4 || b->items[1]->kind != SX_SYM || !sx_head_is(b->items[2], "Body") || b->items[2]->n != 3)
            { res = dc_invalid(m, "BlockPartition %s: expected (Block Name (Body ($x) predicate) representative)", pn); goto out; }
        t->bn[t->nb] = b->items[1]->text; t->bd[t->nb] = b->items[2]; t->rep[t->nb] = rep_value(t, decl_bvw(m, cn), b->items[3]); t->nb++;
    }
    if (!t->nb) { res = dc_invalid(m, "BlockPartition %s: no blocks", pn); goto out; }
    for (size_t k = 2; k < bp->n; k++) {   /* as ops_sym.c: Any fills the actions not yet given a successor of its block */
        const Sx *s = bp->items[k]; int a = -1, i = -1, j = -1;
        if (!sx_head_is(s, "Successor")) continue;
        if (s->n != 4 || s->items[1]->kind != SX_SYM || s->items[2]->kind != SX_SYM || s->items[3]->kind != SX_SYM)
            { res = dc_invalid(m, "BlockPartition %s: expected (Successor action from to)", pn); goto out; }
        for (int b = 0; b < t->nb; b++) { if (!strcmp(t->bn[b], s->items[2]->text)) i = b; if (!strcmp(t->bn[b], s->items[3]->text)) j = b; }
        if (sx_is_sym(s->items[1], "Any")) {
            if (i < 0 || j < 0) { res = dc_invalid(m, "BlockPartition %s: Successor names no block", pn); goto out; }
            for (int x = 0; x < t->nact; x++) if (t->succ[i][x] < 0) t->succ[i][x] = j;
            continue;
        }
        for (int x = 0; x < t->nact; x++) if (!strcmp(t->act[x].label, s->items[1]->text)) a = x;
        if (a < 0 || i < 0 || j < 0) { res = dc_invalid(m, "BlockPartition %s: Successor names no action or block", pn); goto out; }
        t->succ[i][a] = j;
    }
    for (int i = 0; i < t->nb; i++) for (int a = 0; a < t->nact; a++)
        if (t->succ[i][a] < 0) { res = dc_invalid(m, "CheckBlockPartition: no Successor for block %s under action %s", t->bn[i], t->act[a].label); goto out; }
    size_t n = t->n;
    cls = malloc((n + 1) * sizeof *cls); cls2 = malloc((n + 1) * sizeof *cls2);
    if (!cls || !cls2) { res = dc_unsupported(m, "CheckBlockPartition: out of memory"); goto out; }
    TbpFail f; memset(&f, 0, sizeof f);
    int rc = tbp_pass(t, cls, &f);
    if (rc < 0) { res = dc_unsupported(m, "CheckBlockPartition: %s", t->why); goto out; }
    Sx *claim = dc_form("Claim", sx_copy(q), NULL);
    Sx *subj = dc_form("Subject", dc_form("BlockPartition", dc_sym(pn), NULL), dc_form("Machine", dc_sym(mn), NULL), NULL);
    if (rc == 0) {
        int rep = tbp_replay(t, &f);
        Sx *val = dc_form("Value", dc_form("Refuted", dc_form("Obligation", dc_sym(f.obl), NULL), dc_form("Witness", sx_copy(f.wit), NULL), NULL), NULL);
        Sx *ev = dc_form("Evidence", dc_form("Witness", dc_form("State", sx_copy(f.wit), NULL), dc_form("Obligation", dc_sym(f.obl), NULL),
                         dc_form("Detail", sx_str(f.what), NULL), NULL), NULL);
        res = dc_envelope(m, VERDICT_FAILS, rep, claim, subj, val, ev, rep ? NULL : "witness did not replay");
    } else {
        TbpFail g; memset(&g, 0, sizeof g);
        int rc2 = tbp_pass(t, cls2, &g), rep = rc2 == 1 && !memcmp(cls, cls2, n * sizeof *cls);
        Sx *blocks = dc_form("Blocks", NULL), *succ = dc_form("SuccessorMap", NULL);
        for (int b = 0; b < t->nb; b++) {
            long sz = 0; for (size_t k = 0; k < n; k++) if (cls[k] == b) sz++;
            sx_push(blocks, dc_form("Block", dc_sym(t->bn[b]), dc_form("Size", dc_int(sz), NULL), dc_form("Rep", sx_copy(t->rep[b]), NULL), NULL));
        }
        for (size_t k = 2; k < bp->n; k++) if (sx_head_is(bp->items[k], "Successor")) sx_push(succ, sx_copy(bp->items[k]));
        /* digest: the partition text, the machine, and every state with its block, in enumeration order */
        char *bt = sx_print(bp), dg[65]; size_t cap = strlen(bt) + strlen(mn) + 16, len = 0; char *buf = malloc(cap);
        if (buf) len = (size_t)snprintf(buf, cap, "%s|%s|", bt, mn);
        for (size_t k = 0; buf && k < n; k++) {
            char *xs = sx_print(t->st[k]); size_t need = len + strlen(xs) + 32;
            if (need > cap) { char *nb2 = realloc(buf, need * 2); if (!nb2) { free(buf); buf = NULL; free(xs); break; } buf = nb2; cap = need * 2; }
            len += (size_t)snprintf(buf + len, cap - len, "%s=%d;", xs, cls[k]); free(xs);
        }
        if (buf) dc_sha256_hex(buf, len, dg); else snprintf(dg, sizeof dg, "unavailable");
        free(buf); free(bt);
        Sx *val = dc_form("Value", dc_form("Partition", dc_sym(pn), NULL), dc_form("Scope", dc_sym(cn), dc_form("States", dc_int((long)n), NULL), NULL), NULL);
        Sx *ev = dc_form("Evidence", dc_form("Certificate", dc_form("Kind", dc_sym("TablePartition"), NULL), dc_form("ObligationDigest", sx_str(dg), NULL), blocks, succ, NULL), NULL);
        res = dc_envelope(m, VERDICT_HOLDS, rep, claim, subj, val, ev, rep ? NULL : "the second pass gave other blocks");
    }
out:
    free(cls); free(cls2); free(t->st);
    for (size_t i = 0; i < t->nown; i++) sx_free(t->own[i]);
    free(t->own); free(t); return res;
}
