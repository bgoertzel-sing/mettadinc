/* T-CHECKINTERP (ours, beyond release; worked examples step 11): CheckInterpretation on the table engine.
 * Semantics and the rules marked "ours": docs/CHECKINTERP.md (doc04 §3.2, §3.5, §8.5; mg_registry_patch.json).
 *   (CheckInterpretation Old New [(Via h)]): for every state x of the old consumer's machine, in the table engine's
 *   enumeration order, d_new(g_new(x')) = d_old(g_old(x)) with x' = h(x) under Via, else x.  g: the machine's observer,
 *   or the tuple of its observers in declaration order (tabulated); d: the map the consumer's Decode field names.
 *   Checked after two full passes that agree; Refuted with a RecordWitness at the least record whose decisions
 *   differ, replayed alone; InvalidInput naming the mismatch; Unsupported with the reason.
 * Nothing here calls the symbolic engine, and no consumer, machine or port is named here. */
#include "ops_internal.h"
#include "ops_run.h"
#include "api.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    const char *name, *mach, *dec, *custody, *states;   /* states: the machine's (States C) name */
    const Sx *decl, *accepts; int beyond_checked;       /* the Accepts clause admits more than Checked */
    int mi;                                             /* table-engine machine index, -1 when not admitted */
} Cons;

typedef struct { const DcModule *m; Sx **own; size_t nown; char why[400]; } Ci;

static const Sx *ci_decl(const DcModule *m, const char *head, const char *nm) {
    const Sx *s = m->source;
    for (size_t i = 2; s && s->kind == SX_LIST && i < s->n; i++) {
        const Sx *d = s->items[i];
        if (sx_head_is(d, head) && d->n >= 2 && d->items[1]->kind == SX_SYM && !strcmp(d->items[1]->text, nm)) return d;
    }
    return NULL;
}
static const Sx *ci_field(const Sx *d, const char *h) { for (size_t i = 2; d && i < d->n; i++) if (sx_head_is(d->items[i], h)) return d->items[i]; return NULL; }
static const char *ci_sym1(const Sx *f) { return f && f->n == 2 && f->items[1]->kind == SX_SYM ? f->items[1]->text : NULL; }
static void ci_own(Ci *c, Sx *v) { Sx **o = realloc(c->own, (c->nown + 1) * sizeof *o); if (o) { c->own = o; c->own[c->nown++] = v; } else sx_free(v); }

/* the registry forms of Accepts (mg_registry_patch.json): Checked [Estimated] [(Conditional entry ...)], entries
 * (TrustedBackend solver ...) or (Assumption name ...).  1 ok (*beyond set), 0 not a registry form */
static int ci_accepts_ok(const Sx *a, int *beyond) {
    size_t i = 1; *beyond = 0;
    if (!a || a->n < 2 || !sx_is_sym(a->items[1], "Checked")) return 0;
    i = 2;
    if (i < a->n && sx_is_sym(a->items[i], "Estimated")) { *beyond = 1; i++; }
    if (i < a->n && sx_head_is(a->items[i], "Conditional")) {
        const Sx *c = a->items[i]; if (c->n < 2) return 0;
        for (size_t k = 1; k < c->n; k++) {
            const Sx *e = c->items[k];
            if (!(sx_head_is(e, "TrustedBackend") || sx_head_is(e, "Assumption")) || e->n < 2) return 0;
            for (size_t j = 1; j < e->n; j++) if (e->items[j]->kind != SX_SYM) return 0;
        }
        *beyond = 1; i++;
    }
    return i == a->n;
}

/* read consumer nm: NULL ok, else an InvalidInput result */
static Sx *ci_consumer(const DcModule *m, const char *nm, Cons *c) {
    memset(c, 0, sizeof *c); c->name = nm; c->mi = -1;
    const Sx *d = ci_decl(m, "Consumer", nm);
    if (!d) return dc_invalid(m, "CheckInterpretation: %s names no Consumer", nm);
    c->decl = d;
    if (!(c->mach = ci_sym1(ci_field(d, "Of")))) return dc_invalid(m, "Consumer %s: (Of Machine) missing", nm);
    c->custody = ci_sym1(ci_field(d, "Custody"));
    if (!c->custody || (strcmp(c->custody, "Frame") && strcmp(c->custody, "Agent")))
        return dc_invalid(m, "Consumer %s: (Custody Frame) or (Custody Agent) missing", nm);
    c->accepts = ci_field(d, "Accepts");
    if (!c->accepts) return dc_invalid(m, "Consumer %s: (Accepts ..) missing", nm);
    if (!ci_accepts_ok(c->accepts, &c->beyond_checked))
        return dc_invalid(m, "Consumer %s: Accepts clause is not a registry form (Checked [Estimated] [(Conditional (TrustedBackend s ..) | (Assumption n ..) ..)])", nm);
    const Sx *md = ci_decl(m, "Machine", c->mach);
    if (!md) return dc_invalid(m, "Consumer %s: %s names no Machine", nm, c->mach);
    c->states = ci_sym1(ci_field(md, "States"));
    if (!(c->dec = ci_sym1(ci_field(d, "Decode"))))
        return dc_invalid(m, "CheckInterpretation: Consumer %s declares no decoder (Decode map), so its answers have no declared meaning", nm);
    if (!ci_decl(m, "Map", c->dec)) return dc_invalid(m, "Consumer %s: decoder %s names no Map", nm, c->dec);
    return NULL;
}

/* map mapi (tabulated) or map name mn at x: borrowed or owned by c; NULL with c->why set */
static const Sx *ci_map_at(Ci *c, int mapi, const char *mn, const Sx *x, const char *what) {
    const DcModule *m = c->m;
    if (mapi < 0) mapi = dc_find_map(m, mn);
    if (mapi >= 0) {
        const DcMap *mp = &m->map[mapi]; int i = dc_carrier_index(&m->car[mp->from], x);
        if (i >= 0 && mp->table && mp->table[i] >= 0 && (size_t)mp->table[i] < m->car[mp->to].n) return m->car[mp->to].elems[mp->table[i]];
        mn = mp->name;
    }
    const Sx *d = ci_decl(m, "Map", mn), *tb = ci_field(d, "Table");
    if (tb) {   /* a (Table (key value) ..) map: the value of the entry whose key equals x */
        for (size_t k = 1; k < tb->n; k++) {
            const Sx *e = tb->items[k];
            if (e->kind == SX_LIST && e->n == 2 && sx_equal(e->items[0], x)) return e->items[1];
        }
    } else {
        Sx *v = NULL; char w[300]; int rc = dc_eval_map_at_logic(m, mn, x, &v, w, sizeof w);
        if (rc == 1 && v) { ci_own(c, v); return v; }
        sx_free(v);
        char *xs = sx_print(x);
        snprintf(c->why, sizeof c->why, "%s %s has no value at %s%s%s", what, mn, xs, w[0] ? ": " : "", w);
        free(xs); return NULL;
    }
    char *xs = sx_print(x);
    snprintf(c->why, sizeof c->why, "%s %s has no value at %s", what, mn, xs);
    free(xs); return NULL;
}
/* the goal answer of machine mi at x: its observer's value, or the tuple of its observers' values in declaration order */
static const Sx *ci_answer(Ci *c, int mi, const Sx *x) {
    const DcMachine *M = &c->m->mach[mi];
    if (M->nobs == 1) return ci_map_at(c, M->obs[0].map, NULL, x, "observer");
    Sx *t = sx_list(); sx_push(t, sx_sym("Tuple"));
    for (size_t k = 0; k < M->nobs; k++) {
        const Sx *v = ci_map_at(c, M->obs[k].map, NULL, x, "observer");
        if (!v) { sx_free(t); return NULL; }
        sx_push(t, sx_copy(v));
    }
    ci_own(c, t); return t;
}
typedef struct { const Sx *x, *y, *ao, *an, *dold, *dnew; } CiRow;
/* one record: 1 decisions equal, 0 differ, -1 no value (c->why) */
static int ci_row(Ci *c, const Cons *o, const Cons *n, int hmap, const Sx *x, CiRow *r) {
    memset(r, 0, sizeof *r); r->x = x; r->y = x;
    if (hmap >= 0 && !(r->y = ci_map_at(c, hmap, NULL, x, "the Via map"))) return -1;
    if (!(r->ao = ci_answer(c, o->mi, x)) || !(r->an = ci_answer(c, n->mi, r->y))) return -1;
    if (!(r->dold = ci_map_at(c, -1, o->dec, r->ao, "decoder")) || !(r->dnew = ci_map_at(c, -1, n->dec, r->an, "decoder"))) return -1;
    return sx_equal(r->dold, r->dnew) ? 1 : 0;
}

/* the consumer's machine as the table engine admitted it: NULL ok (c->mi set), else Unsupported (ours, rule 1) */
static Sx *ci_machine(const DcModule *m, Cons *c) {
    c->mi = dc_find_machine(m, c->mach);
    if (c->mi < 0) {
        const char *sw = dc_skip_why(m, c->mach);
        return dc_unsupported(m, "CheckInterpretation: Consumer %s: Machine %s is outside the M2 fragment%s%s", c->name, c->mach, sw && *sw ? ": " : "", sw && *sw ? sw : "");
    }
    const DcMachine *M = &m->mach[c->mi];
    if (M->graded_obs || M->bagged) return dc_unsupported(m, "CheckInterpretation: Consumer %s: Machine %s has graded or bagged ports; the table path compares exact answers of a deterministic machine", c->name, c->mach);
    if (!M->nobs) return dc_invalid(m, "CheckInterpretation: Consumer %s: Machine %s has no observer, so it gives no answer", c->name, c->mach);
    for (size_t k = 0; k < M->nobs; k++) if (M->obs[k].tol >= 0)
        return dc_unsupported(m, "CheckInterpretation: Consumer %s: Machine %s observer %s carries (Values Tol); the table path compares exact answers", c->name, c->mach, M->obs[k].label);
    return NULL;
}

static Sx *ci_witness(const CiRow *w) {
    return dc_form("RecordWitness", dc_form("Record", sx_copy(w->x), NULL), dc_form("OldAnswer", sx_copy(w->ao), NULL), dc_form("NewAnswer", sx_copy(w->an), NULL),
                   dc_form("OldDecision", sx_copy(w->dold), NULL), dc_form("NewDecision", sx_copy(w->dnew), NULL), NULL);
}
static Sx *ci_decoder(const Cons *c) {
    return dc_form("Decoder", dc_sym(c->name), dc_form("Map", dc_sym(c->dec), NULL), dc_form("Custody", dc_sym(c->custody), NULL), NULL);
}

static void ci_cat(char **buf, size_t *len, size_t *cap, const char *s) {
    if (!*buf) return;
    size_t k = strlen(s);
    if (*len + k + 2 > *cap) { size_t nc = (*len + k + 2) * 2; char *nb = realloc(*buf, nc); if (!nb) { free(*buf); *buf = NULL; return; } *buf = nb; *cap = nc; }
    memcpy(*buf + *len, s, k); *len += k; (*buf)[*len] = '|'; (*len)++; (*buf)[*len] = 0;
}
static void ci_cat_sx(char **buf, size_t *len, size_t *cap, const Sx *x) { char *s = x ? sx_print(x) : NULL; ci_cat(buf, len, cap, s ? s : "-"); free(s); }

Sx *dc_req_table_interp(DcRun *r, const Sx *q) {
    DcModule *m = r->m; const char *vn = NULL;
    if (q->n == 4 && sx_head_is(q->items[3], "Budget"))
        return dc_unsupported(m, "CheckInterpretation: (Budget ..) bounds a search; the table engine checks every record and takes no budget");
    if ((q->n != 3 && q->n != 4) || q->items[1]->kind != SX_SYM || q->items[2]->kind != SX_SYM
        || (q->n == 4 && !(vn = ci_sym1(sx_head_is(q->items[3], "Via") ? q->items[3] : NULL))))
        return dc_invalid(m, "CheckInterpretation: expected (CheckInterpretation OldConsumer NewConsumer [(Via AbstractionMap)])");
    Cons o, n; Sx *res;
    if ((res = ci_consumer(m, q->items[1]->text, &o)) || (res = ci_consumer(m, q->items[2]->text, &n))) return res;
    const Sx *ad = NULL;
    if (vn) {
        ad = ci_decl(m, "AbstractionMap", vn);
        if (!ad) return dc_invalid(m, "CheckInterpretation: Via %s names no AbstractionMap", vn);
        const char *src = ci_sym1(ci_field(ad, "Source")), *tgt = ci_sym1(ci_field(ad, "Target"));
        if (!src || strcmp(src, o.mach))
            return dc_invalid(m, "CheckInterpretation: Via %s: its Source %s is not Machine %s of the old consumer %s", vn, src ? src : "(not a machine name)", o.mach, o.name);
        if (!tgt || strcmp(tgt, n.mach))
            return dc_invalid(m, "CheckInterpretation: Via %s: its Target %s is not Machine %s of the new consumer %s", vn, tgt ? tgt : "(not a machine name)", n.mach, n.name);
    } else if (!o.states || !n.states || strcmp(o.states, n.states))
        return dc_invalid(m, "CheckInterpretation: Machine %s of %s reads carrier %s and Machine %s of %s reads carrier %s; records of different schemas need (Via AbstractionMap)",
                          o.mach, o.name, o.states ? o.states : "?", n.mach, n.name, n.states ? n.states : "?");
    /* ours, rule 2: the Accepts check reads custody */
    for (int k = 0; k < 2; k++) { const Cons *c = k ? &n : &o;
        if (c->beyond_checked && !strcmp(c->custody, "Frame")) {
            char *as = sx_print(c->accepts);
            res = dc_unsupported(m, "CheckInterpretation: Consumer %s has (Custody Frame) and %s, which admits more than Checked; a frame consumer accepts only Checked results unless the external ceremony records otherwise, and no form of the language records that ceremony", c->name, as);
            free(as); return res;
        } }
    if ((res = ci_machine(m, &o)) || (res = ci_machine(m, &n))) return res;
    int hmap = -1;
    if (vn) { int ai = dc_find_abs(m, vn);
        if (ai < 0) return dc_unsupported(m, "CheckInterpretation: AbstractionMap %s is outside the M2 fragment", vn);
        hmap = m->abs[ai].map; }
    const DcCarrier *S = &m->car[m->mach[o.mi].states], *T = &m->car[m->mach[n.mi].states];
    Ci *c = calloc(1, sizeof *c); if (!c) return dc_unsupported(m, "CheckInterpretation: out of memory");
    c->m = m; CiRow w; int rc = 1; size_t k;
    for (k = 0; hmap >= 0 && k < S->n; k++) {   /* InvalidInput first: h must stay in the new machine's states */
        const Sx *y = ci_map_at(c, hmap, NULL, S->elems[k], "the Via map");
        if (!y) { res = dc_unsupported(m, "CheckInterpretation: %s", c->why); goto out; }
        if (dc_carrier_index(T, y) < 0) {
            char *xs = sx_print(S->elems[k]), *ys = sx_print(y);
            res = dc_invalid(m, "CheckInterpretation: Via %s leaves the states of Machine %s: it maps %s to %s, which is not in carrier %s", vn, n.mach, xs, ys, T->name);
            free(xs); free(ys); goto out;
        }
    }
    for (k = 0; k < S->n; k++) {
        rc = ci_row(c, &o, &n, hmap, S->elems[k], &w);
        if (rc < 0) { res = dc_unsupported(m, "CheckInterpretation: %s", c->why); goto out; }
        if (rc == 0) break;
    }
    Sx *claim = dc_form("Claim", sx_copy(q), NULL);
    Sx *subj = dc_form("Subject", dc_form("Consumer", dc_sym(o.name), NULL), dc_form("Consumer", dc_sym(n.name), NULL),
                       dc_form("Machine", dc_sym(o.mach), NULL), dc_form("Machine", dc_sym(n.mach), NULL), NULL);
    if (vn) sx_push(subj, dc_form("Via", dc_sym(vn), NULL));
    Sx *decs = dc_form("Decoders", ci_decoder(&o), ci_decoder(&n), NULL);
    if (rc == 0) {
        CiRow w2; int rep = ci_row(c, &o, &n, hmap, w.x, &w2) == 0 && sx_equal(w2.dold, w.dold) && sx_equal(w2.dnew, w.dnew);
        Sx *val = dc_form("Value", dc_form("Refuted", ci_witness(&w), NULL), NULL);
        Sx *ev = dc_form("Evidence", dc_form("Witness", ci_witness(&w), NULL), decs, NULL);
        res = dc_envelope(m, VERDICT_FAILS, rep, claim, subj, val, ev, rep ? NULL : "witness did not replay");
    } else {
        /* second full pass, and the digest of what the result is bound to: both consumers, both machines, both
         * decoders, the Via map, and every record with its two decisions in enumeration order */
        char *buf = malloc(256), dg[65]; size_t len = 0, cap = 256; int rep = 1; if (buf) buf[0] = 0;
        ci_cat_sx(&buf, &len, &cap, o.decl); ci_cat_sx(&buf, &len, &cap, n.decl);
        ci_cat_sx(&buf, &len, &cap, ci_decl(m, "Machine", o.mach)); ci_cat_sx(&buf, &len, &cap, ci_decl(m, "Machine", n.mach));
        ci_cat_sx(&buf, &len, &cap, ci_decl(m, "Map", o.dec)); ci_cat_sx(&buf, &len, &cap, ci_decl(m, "Map", n.dec)); ci_cat_sx(&buf, &len, &cap, ad);
        for (k = 0; k < S->n; k++) {
            CiRow w2; if (ci_row(c, &o, &n, hmap, S->elems[k], &w2) != 1) { rep = 0; break; }
            ci_cat_sx(&buf, &len, &cap, w2.x); ci_cat_sx(&buf, &len, &cap, w2.dold); ci_cat_sx(&buf, &len, &cap, w2.dnew);
        }
        if (buf) dc_sha256_hex(buf, len, dg); else snprintf(dg, sizeof dg, "unavailable");
        free(buf);
        Sx *obs = dc_form("Observers", NULL);
        for (int j = 0; j < 2; j++) { const DcMachine *M = &m->mach[j ? n.mi : o.mi]; Sx *l = dc_form("Machine", dc_sym(M->name), NULL);
            for (size_t p = 0; p < M->nobs; p++) sx_push(l, dc_sym(M->obs[p].label));
            sx_push(obs, l); }
        Sx *val = dc_form("Value", dc_form("Interpretation", dc_sym("Holds"), NULL), dc_form("Scope", dc_sym(S->name), dc_form("Records", dc_int((long)S->n), NULL), NULL), NULL);
        Sx *ev = dc_form("Evidence", dc_form("Certificate", dc_form("Kind", dc_sym("TableInterpretation"), NULL), dc_form("ObligationDigest", sx_str(dg), NULL), decs, obs, NULL), NULL);
        res = dc_envelope(m, VERDICT_HOLDS, rep, claim, subj, val, ev, rep ? NULL : "the second pass gave other decisions");
    }
out:
    for (size_t i = 0; i < c->nown; i++) sx_free(c->own[i]);
    free(c->own); free(c); return res;
}
