/* Embedding API (see api.h). */
#include "api.h"
#include "ops.h"
#include "binding.h"
#include "admit.h"
#include "ops_internal.h"
#include "families.h"
#include "registry.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "ops_stats.h"
void dc_sha256_hex(const char *data, size_t n, char out[65]);

static Sx *bare(const char *status, const char *mod, const char *reason) {
    Sx *l = sx_list(); sx_push(l, sx_sym("Result"));
    Sx *s = sx_list(); sx_push(s, sx_sym("Status")); sx_push(s, sx_sym(status)); sx_push(l, s);
    Sx *b = sx_list(); sx_push(b, sx_sym("Binding"));
    Sx *m = sx_list(); sx_push(m, sx_sym("Module")); sx_push(m, sx_sym(mod)); sx_push(b, m); sx_push(l, b);
    Sx *r = sx_list(); sx_push(r, sx_sym("Reason")); sx_push(r, sx_str(reason)); sx_push(l, r);
    return l;
}

/* M1 admission (admit.c, registry-driven): 0 admitted, 1 InvalidInput, 2 outside
 * the first release (Unsupported); why gets the first diagnostic of module mn or
 * of this run form, or the release reason. */
static const char *g_source_name = "input";
void dc_eval_set_source_name(const char *name) { g_source_name = name && *name ? name : "input"; }
static int g_beyond = 0;   /* M4 opt-in, see api.h */
void dc_eval_set_beyond_release(int on) { g_beyond = on ? 1 : 0; }
int dc_eval_beyond_release(void) { return g_beyond; }
/* T-M2-LARGE (ours): ops_internal.h */
size_t dc_m2_state_cap(void) { return g_beyond ? DC_M2_BEYOND_MAX_STATES : DC_M2_RELEASE_MAX_STATES; }

static int m1_admission(const Sx *all, const char *mn, const Sx *req, char *why, size_t wn) {
    DcAdmission a; int rc = 0;
    dc_admit_modules(all, g_source_name, &a);
    Sx *run = sx_list(); sx_push(run, sx_sym("dc.run")); sx_push(run, sx_sym(mn)); sx_push(run, sx_copy(req));
    size_t before = a.diag.n;
    dc_admit_run(&a, run);
    /* An Import of a module that is not in this file cannot be resolved in a
     * single-file run (dcalc --admit FILE... resolves it across files).  As in
     * M0, the module is answered Unsupported, not InvalidInput: nothing is
     * wrong with it that this run can see. */
    for (size_t i = 0; i < before && !rc; i++)
        if (!strcmp(a.diag.v[i].mod, mn) && strstr(a.diag.v[i].msg, ": Import of unknown module ")) {
            snprintf(why, wn, "%s (imported from outside this file; a single-file run cannot resolve it)", a.diag.v[i].msg); rc = 2;
        }
    for (size_t i = 0; i < a.diag.n && !rc; i++)
        if (!strcmp(a.diag.v[i].mod, mn) || i >= before) { snprintf(why, wn, "%s", a.diag.v[i].msg); rc = 1; }
    if (!rc) { DcAModule *m = dc_admit_find(&a, mn); char b[256]; const char *u = m ? (g_beyond ? dc_admit_unsupported_beyond : dc_admit_unsupported)(m, b, sizeof b) : NULL;
               if (u) { snprintf(why, wn, "%s", u); rc = 2; } }
    sx_free(run); dc_admission_free(&a);
    return rc;
}

/* WX-TRANSFER D4 (t-2026-12-02-mettadinc-wx-transfer): an Only-named MethodSystem, Transfer or Derive is copied with the
 * closure of the home declarations it refers to (spec l.1751: Import brings declarations from an immutable module, so its
 * names keep their home meaning).  A dependency not named in Only that the importer declares differently is copied as
 * <Home>__<name> and every reference in the copies is rewritten; an identical importer declaration is reused.  Modules
 * with no such Only name are copied exactly as before. */
#define M6_ND 512
#define M6_NR 64
static int m6_kind(const Sx *e) {
    return (sx_head_is(e, "Carrier") || sx_head_is(e, "Map") || sx_head_is(e, "Tolerance") || sx_head_is(e, "MethodSystem")
            || sx_head_is(e, "Transfer") || sx_head_is(e, "Derive")) && e->n >= 2 && e->items[1]->kind == SX_SYM;
}
static int m6_in_only(const Sx *only, const char *n) {
    for (size_t j = 1; j < only->n; j++) if (sx_is_sym(only->items[j], n)) return 1;
    return 0;
}
static void m6_mark(const Sx *src, const Sx *x, char *need) {
    if (x->kind == SX_SYM) {
        for (size_t k = 2; k < src->n && k < M6_ND; k++) { const Sx *e = src->items[k];
            if (!need[k] && m6_kind(e) && sx_is_sym(x, e->items[1]->text)) { need[k] = 1; for (size_t i = 2; i < e->n; i++) m6_mark(src, e->items[i], need); } }
        return;
    }
    if (x->kind != SX_LIST) return;
    for (size_t i = 0; i < x->n; i++) m6_mark(src, x->items[i], need);
}
static Sx *m6_ren(const Sx *x, const char **from, char (*to)[256], int nr) {
    if (x->kind == SX_SYM) { for (int i = 0; i < nr; i++) if (sx_is_sym(x, from[i])) return sx_sym(to[i]); return sx_copy(x); }
    if (x->kind != SX_LIST) return sx_copy(x);
    Sx *l = sx_list(); for (size_t i = 0; i < x->n; i++) sx_push(l, m6_ren(x->items[i], from, to, nr)); return l;
}
/* wx-transfer review 1 F1: does x mention the symbol n anywhere? */
static int m6_mentions(const Sx *x, const char *n) {
    if (x->kind == SX_SYM) return sx_is_sym(x, n);
    if (x->kind != SX_LIST) return 0;
    for (size_t i = 0; i < x->n; i++) if (m6_mentions(x->items[i], n)) return 1;
    return 0;
}
/* WX-TRANSFER-2 review 1 (high): does module form item e declare a name?  Any head in the registry's "declarations"
 * section (the list admit.c's scan_module reads: Symmetry, Machine, Representation, Measure, ... as well as the six
 * heads m6_kind copies), named by a symbol. */
static int m6_any_decl(const Sx *e) {
    return e->kind == SX_LIST && e->n >= 2 && e->items[0]->kind == SX_SYM && dc_reg_decl(e->items[0]->text)
           && e->items[1]->kind == SX_SYM;
}
static int m6_declared(const Sx *raw, const char *n) {
    for (size_t q = 2; q < raw->n; q++) if (m6_any_decl(raw->items[q]) && sx_is_sym(raw->items[q]->items[1], n)) return 1;
    return 0;
}

/* WX-TRANSFER-2 (wx-transfer review 2 F1): a module that imports a name via (Import M (Only .. n ..)) and also
 * declares n (any declaration head named n: Carrier, Map, Symmetry, Machine, ...; review 1) is InvalidInput: the inliner
 * would put two declarations of n in one module and a request would read whichever comes first.  Checked for
 * every module in both modes, whatever its Use list (review 5: a plain Crisp module that imports S via Only and declares
 * its own Carrier S answered Checked); 1 with why set, else 0. */
static int m6_only_redeclared(const Sx *raw, char *why, size_t wn) {
    for (size_t i = 2; i < raw->n; i++) {
        const Sx *d = raw->items[i];
        if (!sx_head_is(d, "Import") || d->n < 3 || d->items[1]->kind != SX_SYM) continue;
        for (size_t k = 2; k < d->n; k++) if (sx_head_is(d->items[k], "Only"))
            for (size_t j = 1; j < d->items[k]->n; j++) {
                const Sx *nm = d->items[k]->items[j];
                if (nm->kind != SX_SYM) continue;
                for (size_t q = 2; q < raw->n; q++) if (m6_any_decl(raw->items[q]) && sx_is_sym(raw->items[q]->items[1], nm->text)) {
                    snprintf(why, wn, "Import %s: Only names %s, which this module also declares (%s %s); an imported name must not be redeclared",
                             d->items[1]->text, nm->text, raw->items[q]->items[0]->text, nm->text);
                    return 1;
                }
            }
    }
    return 0;
}

/* M6 opt-in (beyond release, (Use Contracts)): a same-file (Import M (Only n ...)) copies M's Carrier,
 * Map and Tolerance declarations named in Only into the importing module at the Import, in M's order.
 * Returns a new module form, or NULL when nothing changes. */
static Sx *m6_inline_imports(const Sx *all, const Sx *raw) {
    int uses = 0, any = 0;
    for (size_t i = 2; i < raw->n; i++) if (sx_head_is(raw->items[i], "Use"))
        for (size_t k = 1; k < raw->items[i]->n; k++) if (sx_is_sym(raw->items[i]->items[k], "Contracts") || sx_is_sym(raw->items[i]->items[k], "Transfers")) uses = 1;   /* M6: Contracts, Transfers */
    if (!uses) {   /* T-RESIDUE (beyond release, docs/PLAIN_IMPORTS.md): a same-file (Import M (Only ..)) in a module that uses
                    * neither Contracts/Transfers nor Families is inlined by the same rule (spec grammar
                    * import ::= (Import module-ref (Only name+))); Families keeps its own import path */
        for (size_t i = 2; i < raw->n; i++) if (sx_head_is(raw->items[i], "Use"))
            for (size_t k = 1; k < raw->items[i]->n; k++) if (sx_is_sym(raw->items[i]->items[k], "Families")) return NULL;
        /* the rule does not copy a Machine: an Only that names a Machine of its home module keeps the previous
         * path (the engine reads the home machine itself, e.g. fixture forty_bits FortyBitsScreens) */
        for (size_t i = 2; i < raw->n; i++) {
            const Sx *d = raw->items[i], *hm = NULL;
            if (!sx_head_is(d, "Import") || d->n < 3 || d->items[1]->kind != SX_SYM) continue;
            for (size_t k = 0; all && k < all->n && !hm; k++)
                if (sx_head_is(all->items[k], "DC.Module") && all->items[k]->n >= 2 && sx_is_sym(all->items[k]->items[1], d->items[1]->text)) hm = all->items[k];
            if (!hm) continue;
            for (size_t k = 2; k < d->n; k++) if (sx_head_is(d->items[k], "Only"))
                for (size_t j = 1; j < d->items[k]->n; j++) for (size_t q = 2; q < hm->n; q++)
                    if (sx_head_is(hm->items[q], "Machine") && hm->items[q]->n >= 2 && sx_equal(hm->items[q]->items[1], d->items[k]->items[j])) return NULL;
        }
    }
    Sx *out = sx_list();
    for (size_t i = 0; i < raw->n; i++) {
        const Sx *d = raw->items[i]; sx_push(out, sx_copy(d));
        if (i < 2 || !sx_head_is(d, "Import") || d->n < 3 || d->items[1]->kind != SX_SYM) continue;
        const Sx *only = NULL, *src = NULL;
        for (size_t k = 2; k < d->n; k++) if (sx_head_is(d->items[k], "Only")) only = d->items[k];
        for (size_t k = 0; all && k < all->n; k++)
            if (sx_head_is(all->items[k], "DC.Module") && all->items[k]->n >= 2 && sx_is_sym(all->items[k]->items[1], d->items[1]->text)) { src = all->items[k]; break; }
        if (!only || !src) continue;
        char need[M6_ND] = {0}, skip[M6_ND] = {0}; const char *from[M6_NR]; char to[M6_NR][256]; int nr = 0, bad = 0;   /* WX-TRANSFER D4 */
        for (size_t k = 2; k < src->n && k < M6_ND; k++) { const Sx *e = src->items[k];
            if (m6_kind(e) && m6_in_only(only, e->items[1]->text)) {   /* WX-TRANSFER-2: every Only name seeds the closure (an imported Grid needs Coord, FreeA its predicate) */
                int map = sx_head_is(e, "Map");   /* an Only-named Map seeds through its From and body, not its (To C): evaluating it never needs C,
                                                     so imports that worked before copy nothing new (M6 fixtures byte-identical) */
                need[k] = 1; for (size_t i = 2; i < e->n; i++) if (!(map && sx_head_is(e->items[i], "To"))) m6_mark(src, e->items[i], need); } }
        /* wx-transfer review 1 F1: an importer declaration with the same name is reused only when its text equals
         * the home one AND every home declaration it mentions is itself reused or copied under its home name
         * (deep closure equality, as a fixpoint); otherwise the home declaration is copied under a fresh name. */
        char conf[M6_ND] = {0};
        for (size_t k = 2; k < src->n && k < M6_ND; k++) {
            const Sx *e = src->items[k], *rd = NULL;
            if (!need[k] || m6_in_only(only, e->items[1]->text)) continue;
            /* review 1: any local declaration head takes the name (else the inlined module would hold two declarations of it) */
            for (size_t q = 2; q < raw->n && !rd; q++) if (m6_any_decl(raw->items[q]) && sx_is_sym(raw->items[q]->items[1], e->items[1]->text)) rd = raw->items[q];
            if (!rd) continue;
            conf[k] = 1; if (sx_equal(rd, e)) skip[k] = 1;
        }
        for (int ch = 1; ch; ) { ch = 0;
            for (size_t k = 2; k < src->n && k < M6_ND; k++) if (skip[k])
                for (size_t j = 2; j < src->n && j < M6_ND && skip[k]; j++) if (j != k && conf[j] && !skip[j])
                    for (size_t i = 2; i < src->items[k]->n; i++) if (m6_mentions(src->items[k]->items[i], src->items[j]->items[1]->text)) { skip[k] = 0; ch = 1; break; } }
        for (size_t k = 2; k < src->n && k < M6_ND && !bad; k++) {
            const Sx *e = src->items[k];
            if (!conf[k] || skip[k]) continue;
            if (nr == M6_NR) { bad = 1; break; }
            from[nr] = e->items[1]->text; snprintf(to[nr], sizeof to[nr], "%s__%s", src->items[1]->text, e->items[1]->text);
            if (m6_declared(raw, to[nr])) { bad = 1; break; }
            nr++;
        }
        if (bad) { memset(need, 0, sizeof need); nr = 0; }   /* cannot keep the home meaning: copy nothing extra (the request is refused as before) */
        for (size_t k = 2; k < src->n; k++) {
            const Sx *e = src->items[k];
            /* m6-rest review 2 F1: a Machine named in Only is copied too, but only when a Fork of the importing
             * module names it in (Of Machine), so the spec's split (merge machine in one module, contract in another)
             * can carry a Fork.  Nothing else changes for modules without such a Fork. */
            int forked = 0;
            if (sx_head_is(e, "Machine") && e->n >= 2 && e->items[1]->kind == SX_SYM)
                for (size_t q = 2; q < raw->n; q++) { const Sx *f = raw->items[q];
                    if (!sx_head_is(f, "Fork")) continue;
                    for (size_t r = 2; r < f->n; r++) if (sx_head_is(f->items[r], "Of") && f->items[r]->n == 2 && sx_is_sym(f->items[r]->items[1], e->items[1]->text)) forked = 1; }
            int cmt = (sx_head_is(e, "Carrier") || sx_head_is(e, "Map") || sx_head_is(e, "Tolerance") || forked) && e->n >= 2 && e->items[1]->kind == SX_SYM && m6_in_only(only, e->items[1]->text);
            if (cmt) { sx_push(out, nr ? m6_ren(e, from, to, nr) : sx_copy(e)); any = 1; continue; }
            if (k < M6_ND && need[k] && !skip[k]) { sx_push(out, m6_ren(e, from, to, nr)); any = 1; }   /* WX-TRANSFER D4 */
        }
    }
    if (!any) { sx_free(out); return NULL; }
    return out;
}

/* M7 opt-in (beyond release, (Use Hyperseed), M01): source-level expansion.
 * - (Import M (Only n ...)) of a module in the run universe copies M's declarations other than Profile, Use,
 *   Import and Derive at the Import (every Only name must be declared in M);
 *   (review-1 F7) the copy is M's whole declaration set because Only names (e.g. a Machine) refer to M's other
 *   Maps; visibility is still the Only list: m1_admission refuses an importer that names anything else
 *   (fixture tests/dcalc/m7/fixtures/r7_only_scope.metta, run_m7_gates 'import scope' row);
 * - Schema and Method declarations are dropped; (Derive X (Method args...)) binds the Method's Parameters to the
 *   arguments and unfolds its Body: (LetResult $v E B) becomes (Derive X__v E) and B with $v := X__v, ending
 *   with (Derive X E).  Returns a new module form, or NULL when nothing is expanded. */
#define M7_NV 16
static Sx *m7_subst(const Sx *x, const char **var, Sx **val, int n) {
    if (x->kind == SX_SYM) { for (int i = n - 1; i >= 0; i--) if (sx_is_sym(x, var[i])) return sx_copy(val[i]); return sx_copy(x); }
    if (x->kind != SX_LIST) return sx_copy(x);
    Sx *l = sx_list(); for (size_t i = 0; i < x->n; i++) sx_push(l, m7_subst(x->items[i], var, val, n)); return l;
}
static int m7_body(Sx *out, const char *dn, const Sx *b, const char **var, Sx **val, int n, int depth) {
    if (depth > 8) return -1;
    if (sx_head_is(b, "LetResult") && b->n == 4 && b->items[1]->kind == SX_SYM && b->items[1]->text[0] == '$' && n < M7_NV) {
        char nm[256]; snprintf(nm, sizeof nm, "%s__%s", dn, b->items[1]->text + 1);
        Sx *d = sx_list(); sx_push(d, sx_sym("Derive")); sx_push(d, sx_sym(nm)); sx_push(d, m7_subst(b->items[2], var, val, n)); sx_push(out, d);
        var[n] = b->items[1]->text; val[n] = sx_sym(nm);
        int rc = m7_body(out, dn, b->items[3], var, val, n + 1, depth + 1); sx_free(val[n]); return rc;
    }
    Sx *d = sx_list(); sx_push(d, sx_sym("Derive")); sx_push(d, sx_sym(dn)); sx_push(d, m7_subst(b, var, val, n)); sx_push(out, d);
    return 0;
}
static const Sx *m7_named(const Sx *raw, const char *head, const char *name) {
    for (size_t i = 2; i < raw->n; i++) { const Sx *d = raw->items[i];
        if (sx_head_is(d, head) && d->n >= 2 && sx_is_sym(d->items[1], name)) return d; }
    return NULL;
}
static Sx *m7_expand(const Sx *all, const Sx *raw) {
    int uses = 0, any = 0;
    for (size_t i = 2; i < raw->n; i++) if (sx_head_is(raw->items[i], "Use"))
        for (size_t k = 1; k < raw->items[i]->n; k++) if (sx_is_sym(raw->items[i]->items[k], "Hyperseed") || sx_is_sym(raw->items[i]->items[k], "Discovery")) uses = 1;   /* M7: Hyperseed, Discovery (F07 screens import FortyBits) */
    if (!uses) return NULL;
    Sx *out = sx_list();
    for (size_t i = 0; i < raw->n; i++) {
        const Sx *d = raw->items[i];
        if (i >= 2 && (sx_head_is(d, "Schema") || sx_head_is(d, "Method"))) { any = 1; continue; }
        if (i >= 2 && sx_head_is(d, "Derive") && d->n == 3 && d->items[1]->kind == SX_SYM && d->items[2]->kind == SX_LIST
            && d->items[2]->n >= 1 && d->items[2]->items[0]->kind == SX_SYM) {
            const Sx *mt = m7_named(raw, "Method", d->items[2]->items[0]->text);
            const Sx *pa = mt ? sx_find(mt, "Parameters", 2) : NULL, *bo = mt ? sx_find(mt, "Body", 2) : NULL;
            if (mt && pa && bo && bo->n == 2 && pa->n == d->items[2]->n && pa->n - 1 <= M7_NV) {
                const char *var[M7_NV]; Sx *val[M7_NV]; int n = 0, ok = 1;
                for (size_t k = 1; k < pa->n && ok; k++) {
                    const Sx *p = pa->items[k];
                    if (p->kind != SX_LIST || p->n < 1 || p->items[0]->kind != SX_SYM || p->items[0]->text[0] != '$') { ok = 0; break; }
                    var[n] = p->items[0]->text; val[n] = sx_copy(d->items[2]->items[k]); n++;
                }
                if (ok && m7_body(out, d->items[1]->text, bo->items[1], var, val, n, 0) == 0) any = 1;
                else ok = 0;
                for (int k = 0; k < n; k++) sx_free(val[k]);
                if (ok) continue;
            }
        }
        sx_push(out, sx_copy(d));
        if (i < 2 || !sx_head_is(d, "Import") || d->n < 3 || d->items[1]->kind != SX_SYM) continue;
        const Sx *only = NULL, *src = NULL;
        for (size_t k = 2; k < d->n; k++) if (sx_head_is(d->items[k], "Only")) only = d->items[k];
        for (size_t k = 0; all && k < all->n; k++)
            if (sx_head_is(all->items[k], "DC.Module") && all->items[k]->n >= 2 && sx_is_sym(all->items[k]->items[1], d->items[1]->text)) { src = all->items[k]; break; }
        if (!only || !src || src == raw) continue;
        int found = 1;
        for (size_t j = 1; j < only->n && found; j++) {
            found = 0;
            for (size_t k = 2; k < src->n; k++) { const Sx *e = src->items[k];
                if (e->kind == SX_LIST && e->n >= 2 && sx_is_sym(e->items[1], only->items[j]->kind == SX_SYM ? only->items[j]->text : "")) found = 1; }
        }
        if (!found) continue;
        for (size_t k = 2; k < src->n; k++) { const Sx *e = src->items[k];
            if (sx_head_is(e, "Profile") || sx_head_is(e, "Use") || sx_head_is(e, "Import") || sx_head_is(e, "Derive")) continue;
            if (e->n >= 2 && e->items[1]->kind == SX_SYM && m7_named(raw, e->items[0]->kind == SX_SYM ? e->items[0]->text : "", e->items[1]->text)) continue;   /* the importer's own declaration wins */
            sx_push(out, sx_copy(e)); any = 1; }
    }
    if (!any) { sx_free(out); return NULL; }
    return out;
}

/* T-FOR-NONSYM: the answer is exactly the Families refusal of (For $v C) over a non-symbol carrier */
static int for_nonsym_refusal(const Sx *res) {
    const Sx *st = sx_find(res, "Status", 1), *rs = sx_find(res, "Reason", 1);
    return st && st->n == 2 && sx_is_sym(st->items[1], "Unsupported") && rs && rs->n == 2 && rs->items[1]->text
        && !strcmp(rs->items[1]->text, "Families: (For $v C) on a machine entry needs a symbol carrier C");
}
Sx *dc_eval_request(const Sx *all, const char *basedir, const char *mn, const Sx *req) {
    const Sx *raw = NULL;
    for (size_t i = 0; all && i < all->n; i++) {
        const Sx *f = all->items[i];
        if (sx_head_is(f, "DC.Module") && f->n >= 2 && sx_is_sym(f->items[1], mn)) { raw = f; break; }
    }
    if (!raw) return bare("InvalidInput", mn, "dc.run: field Module names no declared module");
    if (!req) return bare("InvalidInput", mn, "dc.run: field Request missing");
    if (g_beyond)   /* review-1 F6: a kernel imported from MeTTaProN is a blocked dependency (docs/M7-BLOCKED.md), so Unsupported */
        for (size_t i = 2; i < raw->n; i++) { const Sx *d = raw->items[i];
            if (!sx_head_is(d, "TransitionKernel")) continue;
            for (size_t k = 2; k < d->n; k++)
                if (sx_head_is(d->items[k], "Import") && d->items[k]->n >= 2 && sx_is_sym(d->items[k]->items[1], "MeTTaProN"))
                    return bare("Unsupported", mn, "TransitionKernel (Import MeTTaProN ..): the MeTTaProN shared kernel IR is not pinned (blocked dependency, spec 14.2; docs/M7-BLOCKED.md)");
        }
    dc_binding_set_universe(all);
    DcBad *bad = calloc(32, sizeof *bad); char why[512];
    int nbad = dc_binding_scan(raw, basedir, bad, 32);
    Sx *res; int adm;
    if (dc_binding_request(raw, bad, nbad, req, why, sizeof why)) res = bare("InvalidInput", mn, why);
    else if ((adm = m1_admission(all, mn, req, why, sizeof why)) != 0) res = bare(adm == 1 ? "InvalidInput" : "Unsupported", mn, why);
    else if (m6_only_redeclared(raw, why, sizeof why)) res = bare("InvalidInput", mn, why);   /* WX-TRANSFER-2; review 5: every module, both modes */
    else if (g_beyond && sx_head_is(req, "CheckStatistic")) {   /* T-STATS (ours, beyond release): on the module source, docs/STATISTICS.md */
        res = dc_req_statistic(all, raw, mn, req);
    }
    else {
        DcModule *m = calloc(1, sizeof *m); char err[512];
        Sx *inl = g_beyond ? m6_inline_imports(all, raw) : NULL;   /* M6 opt-in */
        if (!inl && g_beyond) inl = m7_expand(all, raw);   /* M7 opt-in */
        char fw[512] = ""; int frc = 0;
        int fam = 0;   /* review 1 F3: set when the Families elaborator produced inl */
        if (!inl) { frc = dc_families_expand(all, raw, &inl, fw, sizeof fw); fam = inl != NULL; }   /* Families (release 1): source-level elaboration */
        else {   /* t-2026-11-26-mettadinc-families-followups-v2 step 3: an M6/M7 rewrite must not skip Families; elaborate
                  the rewritten module too (beyond mode only: inl is NULL in release) */
            Sx *g = sx_list(), *e2 = NULL;   /* the rewrite already inlined the Imports; drop them so Families does not copy twice */
            for (size_t i = 0; i < inl->n; i++) if (i < 2 || !sx_head_is(inl->items[i], "Import")) sx_push(g, sx_copy(inl->items[i]));
            frc = dc_families_expand(all, g, &e2, fw, sizeof fw); sx_free(g);
            if (e2) { sx_free(inl); inl = e2; fam = 1; } }
        if (frc == -2) res = bare("Unsupported", mn, fw);
        else if (frc == -3) res = bare("InvalidInput", mn, fw);   /* a shared map rule (maprules.h) broken in a folded Table */
        else if (dc_admit(inl ? inl : raw, m, err, sizeof err) != 0) {
            res = bare(strncmp(err, "[M0]", 4) ? "InvalidInput" : "Unsupported", mn, err);
            dc_module_free(m);   /* review 2 F6: release partially admitted carrier tables */
        }
        else { if (basedir) snprintf(m->basedir, sizeof m->basedir, "%s", basedir);
               if (fam) {   /* review 1 F3: a Families module binds to its source text, not to the elaborated form */
                   char *canon = sx_print(raw); dc_sha256_hex(canon, strlen(canon), m->digest); free(canon);
                   if (m->monitors) m->raw_source = sx_copy(raw); }   /* Monitors: ops_mon.c reads the Parameters/Table maps Families elaborates away */
               DcRun *run = dc_run_new(m); res = dc_run(run, req); dc_run_free(run); dc_module_free(m); }
        free(m); if (inl) sx_free(inl);
    }
    if (g_beyond && res && for_nonsym_refusal(res)) {   /* T-FOR-NONSYM (beyond release only): docs/FOR_SYMBOLIC.md */
        Sx *r2 = dc_req_for_symbolic(all, raw, mn, req);
        if (r2) { sx_free(res); res = r2; }
    }
    free(bad);
    return res;
}

char *dc_eval_text(const char *source, const char *basedir, const char *mn, const char *request) {
    const char *err = NULL; int line = 0; char why[256];
    Sx *all = sx_parse_all(source ? source : "", &err, &line);
    if (!all) { snprintf(why, sizeof why, "dc.run: field Source does not parse (line %d: %s)", line, err); Sx *r = bare("InvalidInput", mn, why); char *s = sx_print(r); sx_free(r); return s; }
    Sx *rq = sx_parse_all(request ? request : "", &err, &line);
    Sx *res;
    if (!rq || rq->n != 1) res = bare("InvalidInput", mn, "dc.run: field Request is not one s-expression");
    else res = dc_eval_request(all, basedir, mn, rq->items[0]);
    char *s = sx_print(res);
    sx_free(res); sx_free(rq); sx_free(all);
    return s;
}
