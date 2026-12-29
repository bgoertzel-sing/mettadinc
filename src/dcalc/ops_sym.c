#define _POSIX_C_SOURCE 200809L   /* mkdtemp, fork/exec for the proof backend */
/* M3: symbolic carriers (BitVector words as BDD variables), term maps as
 * per-bit BDD vectors, signature refinement, cone of influence, reachability
 * with words, and symbolic block-partition admission.  Nothing is tabulated. */
#include <math.h>
#include "ops_internal.h"
#include "api.h"
#include "ops_run.h"
#include "bdd.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/wait.h>

#define SYM_MAXW 64
/* Obligation generator version (spec 15.3: recorded in every certificate it contributes to). */
#define SYM_GEN_VERSION "m3.2"
/* Resources of the current symbolic request (spec 6.2: concrete words touched; no enumeration). */
static long sym_res_words = -1; static size_t sym_res_nodes;
static long sym_res_xcheck;   /* sample words evaluated by internal cross-checks (not part of any answer) */
/* A compiled term value: either a constant (w = -1, k) or w BDD bits (bit 0 first). */
typedef struct { int w; uint64_t k; DcBdd b[SYM_MAXW]; } SymVal;

static int sterr(char *err, size_t es, const char *msg, const Sx *t) {
    char *s = t ? sx_print(t) : NULL;
    snprintf(err, es, "%s%s%.120s", msg, s ? ": " : "", s ? s : "");
    free(s); return -1;
}
/* lowering-unsupported: -2 = well-formed form outside the symbolic fragment (Unsupported). */
static const Sx *sfield(const Sx *d, const char *h);
static int sterr_frag(char *err, size_t es, const char *msg, const Sx *t) { sterr(err, es, msg, t); return -2; }
/* An unresolved name: Unsupported when M1 knows it (builtin type, a Carrier the reader
 * skipped, or an Import the reader does not follow); else a genuine undeclared name. */
static int sterr_name(char *err, size_t es, const char *msg, const Sx *d, const Sx *src, const Sx *f) {
    const char *n = f && f->kind == SX_LIST && f->n > 1 && f->items[1]->kind == SX_SYM ? f->items[1]->text : NULL;
    return dc_name_known_elsewhere(src, n) || sfield(d, "Parameters") ? sterr_frag(err, es, msg, d) : sterr(err, es, msg, d);
}
static int lit_of(const Sx *t, uint64_t *v) {
    if (!t || t->kind != SX_SYM || !t->text[0]) return 0;
    char *e; unsigned long long x = strtoull(t->text, &e, 10);
    if (*e || t->text[0] == '-') return 0;
    *v = x; return 1;
}
/* Make a constant into w bits. */
static void widen(SymVal *v, int w) {
    if (v->w >= 0) return;
    uint64_t k = v->k; v->w = w;
    for (int i = 0; i < w; i++) v->b[i] = (k >> i) & 1 ? 1 : 0;
}

typedef struct { DcBddMgr *bm; const char *var; const DcBdd *xv; int W; char *err; size_t es; } SymCtx;

static int sym_term(SymCtx *c, const Sx *t, SymVal *o);

static int arg_idx(SymCtx *c, const Sx *t, int lim, int *i) {
    uint64_t v;
    if (!lit_of(t, &v) || v >= (uint64_t)lim) return sterr(c->err, c->es, "bit index out of range or not a literal", t);
    *i = (int)v; return 0;
}
static int to_bool(SymCtx *c, SymVal *v, const Sx *t) {
    if (v->w < 0) { if (v->k > 1) return sterr(c->err, c->es, "expected a bit", t); widen(v, 1); }
    if (v->w != 1) return sterr(c->err, c->es, "expected a bit (width 1)", t);
    return 0;
}

static int sym_nat;   /* NatArith heads in symbolic Body terms (doc03 s3.13): set from r->m->natarith in dc_req_sym */
static int nat_symhead(const char *h) { return !strcmp(h, "Le") || !strcmp(h, "Lt") || !strcmp(h, "Min") || !strcmp(h, "Max") || !strcmp(h, "Quot") || !strcmp(h, "Rem"); }
static int lit_bits(uint64_t k) { int n = 0; while (k) { n++; k >>= 1; } return n; }
static int kbit(uint64_t k, int i) { return i < 64 ? (int)((k >> i) & 1) : 0; }
/* unsigned a < b on w bits, bit 0 first: after bit k, lt = (a[0..k] < b[0..k]) */
static DcBdd bdd_ult(DcBddMgr *bm, const DcBdd *a, const DcBdd *b, int w) {
    DcBdd lt = 0;
    for (int k = 0; k < w; k++)
        lt = dc_bdd_or(bm, dc_bdd_and(bm, dc_bdd_not(bm, a[k]), b[k]), dc_bdd_and(bm, dc_bdd_not(bm, dc_bdd_xor(bm, a[k], b[k])), lt));
    return lt;
}
static int sym_term(SymCtx *c, const Sx *t, SymVal *o) {
    DcBddMgr *bm = c->bm;
    memset(o, 0, sizeof *o);
    if (t->kind == SX_SYM) {
        if (!strcmp(t->text, c->var)) { o->w = c->W; memcpy(o->b, c->xv, (size_t)c->W * sizeof(DcBdd)); return 0; }
        if (lit_of(t, &o->k)) { o->w = -1; return 0; }
        return sterr(c->err, c->es, "unknown symbol in Body", t);
    }
    if (t->kind != SX_LIST || t->n == 0 || t->items[0]->kind != SX_SYM) return sterr(c->err, c->es, "bad Body term", t);
    const char *h = t->items[0]->text; size_t n = t->n;
    SymVal a, b; int rc = 0;   /* rev3: a sub-term code below -1 (outside the symbolic fragment) is passed up, not collapsed to -1 */
    if (!strcmp(h, "BitAt") && n == 3) {
        int i; if ((rc = sym_term(c, t->items[1], &a)) || a.w < 0 || arg_idx(c, t->items[2], a.w, &i)) return rc < -1 ? rc : -1;
        o->w = 1; o->b[0] = a.b[i]; return 0;
    }
    if (!strcmp(h, "Gather") && dc_eval_beyond_release() && n >= 3) {   /* (Gather x i1 ... ik): bit j of the result is bit i_j of x */
        if ((rc = sym_term(c, t->items[1], &a)) || a.w < 0) return rc < -1 ? rc : -1;
        if (n - 2 > SYM_MAXW) return sterr(c->err, c->es, "Gather: more indices than the widest word", t);
        for (size_t k = 2; k < n; k++) { int i; if (arg_idx(c, t->items[k], a.w, &i)) return -1; o->b[k - 2] = a.b[i]; }
        o->w = (int)(n - 2); return 0;
    }
    if (!strcmp(h, "Slice") && n == 4) {
        int i, j; if ((rc = sym_term(c, t->items[1], &a)) || a.w < 0 || arg_idx(c, t->items[2], a.w, &i) || arg_idx(c, t->items[3], a.w, &j)) return rc < -1 ? rc : -1;
        if (j < i) return sterr(c->err, c->es, "Slice: empty range", t);
        o->w = j - i + 1; for (int k = i; k <= j; k++) o->b[k - i] = a.b[k]; return 0;
    }
    if (!strcmp(h, "SwapBits") && n == 4) {
        int i, j; if ((rc = sym_term(c, t->items[1], &a)) || a.w < 0 || arg_idx(c, t->items[2], a.w, &i) || arg_idx(c, t->items[3], a.w, &j)) return rc < -1 ? rc : -1;
        *o = a; o->b[i] = a.b[j]; o->b[j] = a.b[i]; return 0;
    }
    if (!strcmp(h, "RotateRange") && n == 4) {   /* up by one: bit k <- bit k-1, bit lo <- bit hi */
        int i, j; if ((rc = sym_term(c, t->items[1], &a)) || a.w < 0 || arg_idx(c, t->items[2], a.w, &i) || arg_idx(c, t->items[3], a.w, &j)) return rc < -1 ? rc : -1;
        if (j < i) return sterr(c->err, c->es, "RotateRange: empty range", t);
        *o = a; for (int k = i + 1; k <= j; k++) o->b[k] = a.b[k - 1]; o->b[i] = a.b[j]; return 0;
    }
    if (!strcmp(h, "If") && n == 4) {   /* Core If on words: a bitwise multiplexer (Families elaboration emits it) */
        SymVal cv;
        if ((rc = sym_term(c, t->items[1], &cv)) || to_bool(c, &cv, t->items[1])) return rc < -1 ? rc : -1;
        if ((rc = sym_term(c, t->items[2], &a)) || (rc = sym_term(c, t->items[3], &b))) return rc < -1 ? rc : -1;
        if (a.w < 0 && b.w < 0) { if (a.k > 1 || b.k > 1) return sterr(c->err, c->es, "constant-only term", t); widen(&a, 1); widen(&b, 1); }
        widen(&a, b.w); widen(&b, a.w);
        if (a.w != b.w) return sterr(c->err, c->es, "width mismatch", t);
        o->w = a.w;
        for (int k = 0; k < a.w; k++) o->b[k] = dc_bdd_ite(bm, cv.b[0], a.b[k], b.b[k]);
        return 0;
    }
    if (!strcmp(h, "SetBit") && n == 4) {
        int i; if ((rc = sym_term(c, t->items[1], &a)) || a.w < 0 || arg_idx(c, t->items[2], a.w, &i)) return rc < -1 ? rc : -1;
        if ((rc = sym_term(c, t->items[3], &b)) || to_bool(c, &b, t->items[3])) return rc < -1 ? rc : -1;
        *o = a; o->b[i] = b.b[0]; return 0;
    }
    if (!strcmp(h, "Parity") && n == 2) {
        if ((rc = sym_term(c, t->items[1], &a)) || a.w < 0) return rc < -1 ? rc : sterr(c->err, c->es, "Parity: expected a vector", t);
        DcBdd p = 0; for (int k = 0; k < a.w; k++) p = dc_bdd_xor(bm, p, a.b[k]);
        o->w = 1; o->b[0] = p; return 0;
    }
    if (!strcmp(h, "IsZero") && n == 2) {
        if ((rc = sym_term(c, t->items[1], &a))) return rc < -1 ? rc : -1;
        if (a.w < 0) { o->w = -1; o->k = a.k == 0; return 0; }
        DcBdd z = 1; for (int k = 0; k < a.w; k++) z = dc_bdd_and(bm, z, dc_bdd_not(bm, a.b[k]));
        o->w = 1; o->b[0] = z; return 0;
    }
    if (!strcmp(h, "Not") && n == 2) {
        if ((rc = sym_term(c, t->items[1], &a)) || to_bool(c, &a, t->items[1])) return rc < -1 ? rc : -1;
        o->w = 1; o->b[0] = dc_bdd_not(bm, a.b[0]); return 0;
    }
    if ((!strcmp(h, "And") || !strcmp(h, "Or") || !strcmp(h, "Xor")) && n == 3) {
        if ((rc = sym_term(c, t->items[1], &a)) || (rc = sym_term(c, t->items[2], &b))) return rc < -1 ? rc : -1;
        if (a.w < 0 && b.w < 0) return sterr(c->err, c->es, "constant-only term", t);
        widen(&a, b.w); widen(&b, a.w);
        if (a.w != b.w) return sterr(c->err, c->es, "width mismatch", t);
        o->w = a.w;
        for (int k = 0; k < a.w; k++)
            o->b[k] = h[0] == 'A' ? dc_bdd_and(bm, a.b[k], b.b[k]) : h[0] == 'O' ? dc_bdd_or(bm, a.b[k], b.b[k]) : dc_bdd_xor(bm, a.b[k], b.b[k]);
        return 0;
    }
    if (!strcmp(h, "Eq") && n == 3) {
        if ((rc = sym_term(c, t->items[1], &a)) || (rc = sym_term(c, t->items[2], &b))) return rc < -1 ? rc : -1;
        if (a.w < 0 && b.w < 0) { o->w = -1; o->k = a.k == b.k; return 0; }
        int w = a.w >= 0 ? a.w : b.w;
        SymVal *cv = a.w < 0 ? &a : b.w < 0 ? &b : NULL;
        if (cv && w < 64 && (cv->k >> w)) { o->w = 1; o->b[0] = 0; return 0; }   /* constant does not fit */
        widen(&a, w); widen(&b, w);
        if (a.w != b.w) return sterr(c->err, c->es, "Eq: width mismatch", t);
        DcBdd e = 1;
        for (int k = 0; k < w; k++) e = dc_bdd_and(bm, e, dc_bdd_not(bm, dc_bdd_xor(bm, a.b[k], b.b[k])));
        o->w = 1; o->b[0] = e; return 0;
    }
    if (sym_nat && nat_symhead(h) && n == 3) {   /* NatArith (doc03 s3.13 l.1170-1172) on unsigned words */
        if ((rc = sym_term(c, t->items[1], &a)) || (rc = sym_term(c, t->items[2], &b))) return rc < -1 ? rc : -1;
        int quot = !strcmp(h, "Quot"), rem = !strcmp(h, "Rem");
        if (quot || rem) {   /* doc03 B.1 l.4395-4396: a positive divisor; restoring division by a constant */
            if (b.w >= 0) return sterr_frag(c->err, c->es, "Quot/Rem: the symbolic backend needs a constant divisor", t);
            if (b.k == 0) return sterr_frag(c->err, c->es, "Quot/Rem by zero: the tagged failure value is not a word", t);
            if (a.w < 0) { o->w = -1; o->k = quot ? a.k / b.k : a.k % b.k; return 0; }
            int w = a.w, dw = lit_bits(b.k);
            if (dw > w) { if (quot) { o->w = w; for (int k = 0; k < w; k++) o->b[k] = 0; } else *o = a; return 0; }
            DcBdd r[SYM_MAXW + 1], q[SYM_MAXW];
            for (int k = 0; k <= dw; k++) r[k] = 0;
            for (int i = w - 1; i >= 0; i--) {
                for (int k = dw; k > 0; k--) r[k] = r[k - 1];
                r[0] = a.b[i];
                DcBdd lt = 0;
                for (int k = 0; k <= dw; k++) { DcBdd dk = kbit(b.k, k);
                    lt = dc_bdd_or(bm, dc_bdd_and(bm, dc_bdd_not(bm, r[k]), dk), dc_bdd_and(bm, dc_bdd_not(bm, dc_bdd_xor(bm, r[k], dk)), lt)); }
                DcBdd ge = dc_bdd_not(bm, lt), br = 0;
                q[i] = ge;
                for (int k = 0; k <= dw; k++) { DcBdd dk = kbit(b.k, k), nr = dc_bdd_not(bm, r[k]);
                    DcBdd sb = dc_bdd_xor(bm, dc_bdd_xor(bm, r[k], dk), br);
                    DcBdd bo = dc_bdd_or(bm, dc_bdd_or(bm, dc_bdd_and(bm, nr, dk), dc_bdd_and(bm, nr, br)), dc_bdd_and(bm, dk, br));
                    r[k] = dc_bdd_ite(bm, ge, sb, r[k]); br = bo; }
            }
            o->w = w;
            for (int k = 0; k < w; k++) o->b[k] = quot ? q[k] : (k < dw ? r[k] : 0);
            return 0;
        }
        int lth = h[0] == 'L', le = lth && h[1] == 'e', mn = !lth && h[1] == 'i';
        if (a.w < 0 && b.w < 0) { o->w = -1; o->k = lth ? (le ? a.k <= b.k : a.k < b.k) : mn ? (a.k < b.k ? a.k : b.k) : (a.k < b.k ? b.k : a.k); return 0; }
        int w = a.w >= 0 ? a.w : b.w;
        SymVal *cv = a.w < 0 ? &a : b.w < 0 ? &b : NULL;
        if (cv && w < 64 && (cv->k >> w)) {   /* the constant exceeds every word of width w */
            int bigb = cv == &b;
            if (lth) { o->w = 1; o->b[0] = bigb ? 1 : 0; return 0; }
            if (mn) { *o = bigb ? a : b; return 0; }
            return sterr_frag(c->err, c->es, "Max: constant wider than the word", t);
        }
        widen(&a, w); widen(&b, w);
        if (a.w != b.w) return sterr(c->err, c->es, "width mismatch", t);
        if (lth) { o->w = 1; o->b[0] = le ? dc_bdd_not(bm, bdd_ult(bm, b.b, a.b, w)) : bdd_ult(bm, a.b, b.b, w); return 0; }
        DcBdd lt = bdd_ult(bm, a.b, b.b, w);
        o->w = w;
        for (int k = 0; k < w; k++) o->b[k] = mn ? dc_bdd_ite(bm, lt, a.b[k], b.b[k]) : dc_bdd_ite(bm, lt, b.b[k], a.b[k]);
        return 0;
    }
    return sterr(c->err, c->es, "Body operator outside the BitVectors fragment", t);
}

/* Independent concrete evaluator (no BDDs): replays witnesses on plain words.
 * Returns 0 and sets *v (value) and *w (width, -1 for an untyped literal), or -1. */
static uint64_t cmask(int w) { return w >= 64 ? ~(uint64_t)0 : (((uint64_t)1 << w) - 1); }
static int sym_ceval(const Sx *t, const char *var, uint64_t x, int W, uint64_t *v, int *w) {
    uint64_t a, b; int wa, wb; uint64_t i, j;
    if (t->kind == SX_SYM) {
        if (!strcmp(t->text, var)) { *v = x & cmask(W); *w = W; return 0; }
        if (lit_of(t, v)) { *w = -1; return 0; }
        return -1;
    }
    if (t->kind != SX_LIST || !t->n || t->items[0]->kind != SX_SYM) return -1;
    const char *h = t->items[0]->text; size_t n = t->n;
#define EV(k, vv, ww) if (sym_ceval(t->items[k], var, x, W, &vv, &ww)) return -1
    if (!strcmp(h, "BitAt") && n == 3) { EV(1, a, wa); if (wa < 0 || !lit_of(t->items[2], &i) || i >= (uint64_t)wa) return -1; *v = (a >> i) & 1; *w = 1; return 0; }
    if (!strcmp(h, "Gather") && dc_eval_beyond_release() && n >= 3 && n - 2 <= 64) { EV(1, a, wa); if (wa < 0) return -1; uint64_t r = 0;
        for (size_t k = 2; k < n; k++) { if (!lit_of(t->items[k], &i) || i >= (uint64_t)wa) return -1; r |= ((a >> i) & 1) << (k - 2); }
        *v = r; *w = (int)(n - 2); return 0; }
    if (!strcmp(h, "Slice") && n == 4) { EV(1, a, wa); if (wa < 0 || !lit_of(t->items[2], &i) || !lit_of(t->items[3], &j) || j < i || j >= (uint64_t)wa) return -1;
        *w = (int)(j - i + 1); *v = (a >> i) & cmask(*w); return 0; }
    if (!strcmp(h, "SwapBits") && n == 4) { EV(1, a, wa); if (wa < 0 || !lit_of(t->items[2], &i) || !lit_of(t->items[3], &j) || i >= (uint64_t)wa || j >= (uint64_t)wa) return -1;
        uint64_t bi = (a >> i) & 1, bj = (a >> j) & 1; a &= ~(((uint64_t)1 << i) | ((uint64_t)1 << j)); *v = a | (bj << i) | (bi << j); *w = wa; return 0; }
    if (!strcmp(h, "RotateRange") && n == 4) { EV(1, a, wa); if (wa < 0 || !lit_of(t->items[2], &i) || !lit_of(t->items[3], &j) || j < i || j >= (uint64_t)wa) return -1;
        int len = (int)(j - i + 1); uint64_t m = cmask(len), f = (a >> i) & m;
        uint64_t r = len == 1 ? f : (((f << 1) | (f >> (len - 1))) & m);
        *v = (a & ~(m << i)) | (r << i); *w = wa; return 0; }
    if (!strcmp(h, "If") && n == 4) { uint64_t cv; int wc; EV(1, cv, wc); if (cv > 1) return -1; EV(2, a, wa); EV(3, b, wb);
        if (wa < 0) wa = wb;
        if (wb < 0) wb = wa;
        if (wa != wb) return -1;
        *v = cv ? a : b; *w = wa; if (*w > 0) *v &= cmask(*w); return 0; }
    if (!strcmp(h, "SetBit") && n == 4) { EV(1, a, wa); EV(3, b, wb); if (wa < 0 || !lit_of(t->items[2], &i) || i >= (uint64_t)wa || b > 1) return -1;
        *v = (a & ~((uint64_t)1 << i)) | (b << i); *w = wa; return 0; }
    if (!strcmp(h, "Parity") && n == 2) { EV(1, a, wa); if (wa < 0) return -1; *v = (uint64_t)__builtin_parityll(a); *w = 1; return 0; }
    if (!strcmp(h, "IsZero") && n == 2) { EV(1, a, wa); *v = a == 0; *w = wa < 0 ? -1 : 1; return 0; }
    if (!strcmp(h, "Not") && n == 2) { EV(1, a, wa); if (a > 1) return -1; *v = !a; *w = 1; return 0; }
    if ((!strcmp(h, "And") || !strcmp(h, "Or") || !strcmp(h, "Xor")) && n == 3) {
        EV(1, a, wa); EV(2, b, wb); if (wa < 0 && wb < 0) return -1;
        int ww = wa >= 0 ? wa : wb; if (wa >= 0 && wb >= 0 && wa != wb) return -1;
        *v = (h[0] == 'A' ? (a & b) : h[0] == 'O' ? (a | b) : (a ^ b)) & cmask(ww); *w = ww; return 0; }
    if (!strcmp(h, "Eq") && n == 3) { EV(1, a, wa); EV(2, b, wb); if (wa >= 0 && wb >= 0 && wa != wb) return -1; *v = a == b; *w = (wa < 0 && wb < 0) ? -1 : 1; return 0; }
    if (sym_nat && nat_symhead(h) && n == 3) {   /* NatArith concrete replay (doc03 s3.13) */
        EV(1, a, wa); EV(2, b, wb); if (wa >= 0 && wb >= 0 && wa != wb) return -1;
        int ww = wa >= 0 ? wa : wb;
        if (h[0] == 'L') { *v = h[1] == 'e' ? a <= b : a < b; *w = ww < 0 ? -1 : 1; return 0; }
        if (!strcmp(h, "Min") || !strcmp(h, "Max")) { *v = (h[1] == 'i') ? (a < b ? a : b) : (a < b ? b : a);
            if (ww >= 0 && (*v & ~cmask(ww))) return -1;
            *w = ww; return 0;
        }
        if (wb >= 0 || b == 0) return -1;
        *v = !strcmp(h, "Quot") ? a / b : a % b; *w = wa; return 0; }
#undef EV
    return -1;
}

/* ---- part 6a: independent Tseitin bit-blaster (proof path; never reads the BDDs) ----
 * Variables 1..W are the word bits x0..x_{W-1}; W+1 is the constant true (unit clause).
 * Gates are numbered in creation order, so every gate depends only on lower variables;
 * gate definitions are kept so an assignment can be computed for self-checks. */
typedef struct { int nv, tru, bad; int *cl; size_t n, cap, ncl; int *gd; size_t gcap; } Cnf;
static void cnf_lit(Cnf *c, int l) {
    if (c->n == c->cap) { size_t nc = c->cap ? 2 * c->cap : 4096; int *t = realloc(c->cl, nc * sizeof *t); if (!t) { c->bad = 1; return; } c->cl = t; c->cap = nc; }
    c->cl[c->n++] = l;
}
static void cnf_add(Cnf *c, int a, int b, int d) { cnf_lit(c, a); if (b) cnf_lit(c, b); if (d) cnf_lit(c, d); cnf_lit(c, 0); c->ncl++; }
static void cnf_free(Cnf *c) { free(c->cl); free(c->gd); memset(c, 0, sizeof *c); }
static int cnf_init(Cnf *c, int W) { memset(c, 0, sizeof *c); c->nv = W + 1; c->tru = W + 1; cnf_add(c, c->tru, 0, 0); return c->bad ? -1 : 0; }
static int cnf_gate(Cnf *c, int op, int a, int b) {
    int g = ++c->nv;
    if ((size_t)(3 * g + 3) > c->gcap) { size_t nc = c->gcap ? 2 * c->gcap : 3 * 4096; while (nc < (size_t)(3 * g + 3)) nc *= 2;
        int *t = realloc(c->gd, nc * sizeof *t); if (!t) { c->bad = 1; return g; } c->gd = t; c->gcap = nc; }
    c->gd[3 * g] = op; c->gd[3 * g + 1] = a; c->gd[3 * g + 2] = b; return g;
}
static int cnf_and(Cnf *c, int a, int b) {
    int T = c->tru;
    if (a == -T || b == -T || a == -b) return -T;
    if (a == T || a == b) return b;
    if (b == T) return a;
    int g = cnf_gate(c, 1, a, b); cnf_add(c, -g, a, 0); cnf_add(c, -g, b, 0); cnf_add(c, g, -a, -b); return g;
}
static int cnf_or(Cnf *c, int a, int b) { return -cnf_and(c, -a, -b); }
static int cnf_xor(Cnf *c, int a, int b) {
    int T = c->tru;
    if (a == T) return -b;
    if (a == -T) return b;
    if (b == T) return -a;
    if (b == -T) return a;
    if (a == b) return -T;
    if (a == -b) return T;
    int g = cnf_gate(c, 2, a, b);
    cnf_add(c, -g, a, b); cnf_add(c, -g, -a, -b); cnf_add(c, g, -a, b); cnf_add(c, g, a, -b); return g;
}
typedef struct { int w; uint64_t k; int b[SYM_MAXW]; } CVal;
typedef struct { Cnf *c; const char *var; const int *xv; int W; } CCtx;
static void cwiden(CCtx *x, CVal *v, int w) {
    if (v->w >= 0) return;
    uint64_t k = v->k; v->w = w;
    for (int i = 0; i < w; i++) v->b[i] = ((k >> i) & 1) ? x->c->tru : -x->c->tru;
}
static int cbool(CCtx *x, CVal *v) {
    if (v->w < 0) { if (v->k > 1) return -1; cwiden(x, v, 1); }
    return v->w == 1 ? 0 : -1;
}
/* NatArith (doc03 s3.13): unsigned a < b on w CNF literals, bit 0 first (independent of bdd_ult) */
static int cnf_ult(Cnf *c, const int *a, const int *b, int w) {
    int lt = -c->tru;
    for (int k = 0; k < w; k++) lt = cnf_or(c, cnf_and(c, -a[k], b[k]), cnf_and(c, -cnf_xor(c, a[k], b[k]), lt));
    return lt;
}
static int cnf_ite(Cnf *c, int f, int g, int h) { return cnf_or(c, cnf_and(c, f, g), cnf_and(c, -f, h)); }
static int cnf_term(CCtx *x, const Sx *t, CVal *o) {
    Cnf *c = x->c; uint64_t i, j; CVal a, b;
    if (t->kind == SX_SYM) {
        if (!strcmp(t->text, x->var)) { o->w = x->W; memcpy(o->b, x->xv, (size_t)x->W * sizeof(int)); return 0; }
        if (lit_of(t, &o->k)) { o->w = -1; return 0; }
        return -1;
    }
    if (t->kind != SX_LIST || !t->n || t->items[0]->kind != SX_SYM) return -1;
    const char *h = t->items[0]->text; size_t n = t->n;
#define CT(k, v) if (cnf_term(x, t->items[k], &v)) return -1
#define IX(k, v, lim) (lit_of(t->items[k], &v) && v < (uint64_t)(lim))
    if (!strcmp(h, "BitAt") && n == 3) { CT(1, a); if (a.w < 0 || !IX(2, i, a.w)) return -1; o->w = 1; o->b[0] = a.b[i]; return 0; }
    if (!strcmp(h, "Gather") && dc_eval_beyond_release() && n >= 3 && n - 2 <= SYM_MAXW) { CT(1, a); if (a.w < 0) return -1;
        for (size_t k = 2; k < n; k++) { if (!IX(k, i, a.w)) return -1; o->b[k - 2] = a.b[i]; } o->w = (int)(n - 2); return 0; }
    if (!strcmp(h, "Slice") && n == 4) { CT(1, a); if (a.w < 0 || !IX(2, i, a.w) || !IX(3, j, a.w) || j < i) return -1;
        o->w = (int)(j - i + 1); for (uint64_t k = i; k <= j; k++) o->b[k - i] = a.b[k]; return 0; }
    if (!strcmp(h, "SwapBits") && n == 4) { CT(1, a); if (a.w < 0 || !IX(2, i, a.w) || !IX(3, j, a.w)) return -1;
        *o = a; o->b[i] = a.b[j]; o->b[j] = a.b[i]; return 0; }
    if (!strcmp(h, "RotateRange") && n == 4) { CT(1, a); if (a.w < 0 || !IX(2, i, a.w) || !IX(3, j, a.w) || j < i) return -1;
        *o = a; for (uint64_t k = i + 1; k <= j; k++) o->b[k] = a.b[k - 1]; o->b[i] = a.b[j]; return 0; }
    if (!strcmp(h, "If") && n == 4) { CVal cv; CT(1, cv); if (cbool(x, &cv)) return -1; CT(2, a); CT(3, b);
        if (a.w < 0 && b.w < 0) { if (a.k > 1 || b.k > 1) return -1; cwiden(x, &a, 1); cwiden(x, &b, 1); }
        cwiden(x, &a, b.w); cwiden(x, &b, a.w); if (a.w != b.w) return -1;
        o->w = a.w; for (int k = 0; k < a.w; k++) o->b[k] = cnf_or(c, cnf_and(c, cv.b[0], a.b[k]), cnf_and(c, -cv.b[0], b.b[k])); return 0; }
    if (!strcmp(h, "SetBit") && n == 4) { CT(1, a); CT(3, b); if (a.w < 0 || !IX(2, i, a.w) || cbool(x, &b)) return -1;
        *o = a; o->b[i] = b.b[0]; return 0; }
    if (!strcmp(h, "Parity") && n == 2) { CT(1, a); if (a.w < 0) return -1;
        int p = -c->tru; for (int k = 0; k < a.w; k++) p = cnf_xor(c, p, a.b[k]); o->w = 1; o->b[0] = p; return 0; }
    if (!strcmp(h, "IsZero") && n == 2) { CT(1, a); if (a.w < 0) { o->w = -1; o->k = a.k == 0; return 0; }
        int z = c->tru; for (int k = 0; k < a.w; k++) z = cnf_and(c, z, -a.b[k]); o->w = 1; o->b[0] = z; return 0; }
    if (!strcmp(h, "Not") && n == 2) { CT(1, a); if (cbool(x, &a)) return -1; o->w = 1; o->b[0] = -a.b[0]; return 0; }
    if ((!strcmp(h, "And") || !strcmp(h, "Or") || !strcmp(h, "Xor")) && n == 3) {
        CT(1, a); CT(2, b); if (a.w < 0 && b.w < 0) return -1;
        cwiden(x, &a, b.w); cwiden(x, &b, a.w); if (a.w != b.w) return -1;
        o->w = a.w;
        for (int k = 0; k < a.w; k++) o->b[k] = h[0] == 'A' ? cnf_and(c, a.b[k], b.b[k]) : h[0] == 'O' ? cnf_or(c, a.b[k], b.b[k]) : cnf_xor(c, a.b[k], b.b[k]);
        return 0;
    }
    if (!strcmp(h, "Eq") && n == 3) {
        CT(1, a); CT(2, b);
        if (a.w < 0 && b.w < 0) { o->w = -1; o->k = a.k == b.k; return 0; }
        int w = a.w >= 0 ? a.w : b.w; CVal *cv = a.w < 0 ? &a : b.w < 0 ? &b : NULL;
        o->w = 1;
        if (cv && w < 64 && (cv->k >> w)) { o->b[0] = -c->tru; return 0; }
        cwiden(x, &a, w); cwiden(x, &b, w); if (a.w != b.w) return -1;
        int e = c->tru; for (int k = 0; k < w; k++) e = cnf_and(c, e, -cnf_xor(c, a.b[k], b.b[k]));
        o->b[0] = e; return 0;
    }
    if (sym_nat && nat_symhead(h) && n == 3) {   /* NatArith (doc03 s3.13 l.1170-1172), Tseitin twin of the sym_term block */
        CT(1, a); CT(2, b);
        int quot = !strcmp(h, "Quot"), rem = !strcmp(h, "Rem");
        if (quot || rem) {   /* doc03 B.1 l.4395-4396: positive constant divisor only */
            if (b.w >= 0 || b.k == 0) return -1;
            if (a.w < 0) { o->w = -1; o->k = quot ? a.k / b.k : a.k % b.k; return 0; }
            int w = a.w, dw = lit_bits(b.k), F = -c->tru;
            if (dw > w) { if (quot) { o->w = w; for (int k = 0; k < w; k++) o->b[k] = F; } else *o = a; return 0; }
            int r[SYM_MAXW + 1], q[SYM_MAXW], d[SYM_MAXW + 1];
            for (int k = 0; k <= dw; k++) { r[k] = F; d[k] = kbit(b.k, k) ? c->tru : F; }
            for (int i2 = w - 1; i2 >= 0; i2--) {
                for (int k = dw; k > 0; k--) r[k] = r[k - 1];
                r[0] = a.b[i2];
                int ge = -cnf_ult(c, r, d, dw + 1), br = F;
                q[i2] = ge;
                for (int k = 0; k <= dw; k++) {
                    int sb = cnf_xor(c, cnf_xor(c, r[k], d[k]), br);
                    int bo = cnf_or(c, cnf_or(c, cnf_and(c, -r[k], d[k]), cnf_and(c, -r[k], br)), cnf_and(c, d[k], br));
                    r[k] = cnf_ite(c, ge, sb, r[k]); br = bo;
                }
            }
            o->w = w;
            for (int k = 0; k < w; k++) o->b[k] = quot ? q[k] : (k < dw ? r[k] : F);
            return 0;
        }
        int lth = h[0] == 'L', le = lth && h[1] == 'e', mn = !lth && h[1] == 'i';
        if (a.w < 0 && b.w < 0) { o->w = -1; o->k = lth ? (le ? a.k <= b.k : a.k < b.k) : mn ? (a.k < b.k ? a.k : b.k) : (a.k < b.k ? b.k : a.k); return 0; }
        int w = a.w >= 0 ? a.w : b.w; CVal *cv = a.w < 0 ? &a : b.w < 0 ? &b : NULL;
        if (cv && w < 64 && (cv->k >> w)) {
            int bigb = cv == &b;
            if (lth) { o->w = 1; o->b[0] = bigb ? c->tru : -c->tru; return 0; }
            if (mn) { *o = bigb ? a : b; return 0; }
            return -1;
        }
        cwiden(x, &a, w); cwiden(x, &b, w); if (a.w != b.w) return -1;
        if (lth) { o->w = 1; o->b[0] = le ? -cnf_ult(c, b.b, a.b, w) : cnf_ult(c, a.b, b.b, w); return 0; }
        int lt = cnf_ult(c, a.b, b.b, w);
        o->w = w;
        for (int k = 0; k < w; k++) o->b[k] = mn ? cnf_ite(c, lt, a.b[k], b.b[k]) : cnf_ite(c, lt, b.b[k], a.b[k]);
        return 0;
    }
#undef CT
#undef IX
    return -1;
}

/* ---- module reader: the symbolic declarations are read from m->source ---- */
#define SYM_NM 64
#define SYM_MAXM 256   /* maps (Families instances are one map each) */
#define SYM_MAXP 128   /* ports per machine (Families For entries expand to one port per element) */
typedef struct { char name[SYM_NM]; int width; const Sx *reach; } SCar;   /* bit vector; reach != NULL: (Reach Machine (From k)) subset */
typedef struct { char name[SYM_NM]; int from, to; const Sx *var, *body; } SMap;
typedef struct { char name[SYM_NM]; int map; } SPort;
typedef struct { char name[SYM_NM]; int states; SPort obs[SYM_MAXP]; int nobs; SPort act[SYM_MAXP]; int nact; } SMach;
typedef struct { char name[SYM_NM]; const Sx *form; } SDecl;
typedef struct {
    SCar car[16]; int ncar; SMap map[SYM_MAXM]; int nmap; SMach mach[8]; int nmach;
    SDecl decl[32]; int ndecl;           /* Representation, BlockPartition, Reach, ... by name */
} SymMod;

static int sfind_car(const SymMod *s, const char *n) { for (int i = 0; i < s->ncar; i++) if (!strcmp(s->car[i].name, n)) return i; return -1; }
static int sfind_map(const SymMod *s, const char *n) { for (int i = 0; i < s->nmap; i++) if (!strcmp(s->map[i].name, n)) return i; return -1; }
static int sfind_mach(const SymMod *s, const char *n) { for (int i = 0; i < s->nmach; i++) if (!strcmp(s->mach[i].name, n)) return i; return -1; }
static const Sx *sfind_decl(const SymMod *s, const char *n) { for (int i = 0; i < s->ndecl; i++) if (!strcmp(s->decl[i].name, n)) return s->decl[i].form; return NULL; }
static const Sx *sfield(const Sx *d, const char *h) { for (size_t i = 2; i < d->n; i++) if (sx_head_is(d->items[i], h)) return d->items[i]; return NULL; }
static int sname(const Sx *f, size_t k, const char **out) {
    if (!f || f->n <= k || f->items[k]->kind != SX_SYM) return -1;
    *out = f->items[k]->text; return 0;
}

static int sym_read(const Sx *src, SymMod *s, char *err, size_t es) {
    memset(s, 0, sizeof *s);
    for (size_t i = 2; i < src->n; i++) {
        const Sx *d = src->items[i]; const char *nm, *t;
        if (d->kind != SX_LIST || d->n < 2 || d->items[0]->kind != SX_SYM) continue;
        const char *h = d->items[0]->text;
        if (!strcmp(h, "Profile") || !strcmp(h, "Use") || !strcmp(h, "Derive")) continue;
        if (sname(d, 1, &nm) || strlen(nm) >= SYM_NM) return sterr(err, es, "declaration without a name", d);
        if (!strcmp(h, "Carrier")) {
            if (s->ncar == 16) return sterr(err, es, "too many carriers", d);
            const Sx *of = sfield(d, "Of"); SCar *c = &s->car[s->ncar];
            snprintf(c->name, SYM_NM, "%s", nm);
            if (of && of->n == 2 && sx_head_is(of->items[1], "BitVector") && of->items[1]->n == 2) {
                uint64_t w; if (!lit_of(of->items[1]->items[1], &w) || w < 1 || w > SYM_MAXW) return sterr(err, es, "BitVector width outside 1..64", d);
                const Sx *rc = sfield(d, "Reach");
                if (rc) {
                    if (rc->n != 3 || rc->items[1]->kind != SX_SYM || !sx_head_is(rc->items[2], "From") || rc->items[2]->n != 2)
                        return sterr(err, es, "expected (Reach Machine (From word))", d);
                    c->reach = rc;
                } else if (!sfield(d, "All")) return sterr_frag(err, es, "symbolic carrier must be (All) or (Reach ..)", d);
                c->width = (int)w;
            } else {
                const Sx *en = sfield(d, "Enum");      /* (Enum 0 1 ..): Nat literals 0..2^k-1 */
                if (!en || en->n < 2) return sterr_frag(err, es, "carrier is neither (BitVector w) nor (Enum ..)", d);
                /* review 1 finding 1: a duplicate element is a spec violation (InvalidInput), checked before any fragment limit. */
                for (size_t a = 1; a < en->n; a++)
                    for (size_t b = a + 1; b < en->n; b++)
                        if (sx_equal(en->items[a], en->items[b])) return sterr(err, es, "Enum: duplicate element", en->items[b]);
                uint64_t v, mx = 0;
                for (size_t k = 1; k < en->n; k++) { if (!lit_of(en->items[k], &v) || v != k - 1) return sterr_frag(err, es, "Enum must be 0..n-1", d); mx = v; }
                int w = 1; while (w < 63 && (mx >> w)) w++;
                if (((uint64_t)1 << w) != mx + 1) return sterr_frag(err, es, "Enum size must be a power of two on a symbolic module", d);
                c->width = w;
            }
            s->ncar++;
        } else if (!strcmp(h, "Map")) {
            if (s->nmap == SYM_MAXM) return sterr(err, es, "too many maps", d);
            SMap *mp = &s->map[s->nmap]; snprintf(mp->name, SYM_NM, "%s", nm);
            const Sx *fr = sfield(d, "From"), *to = sfield(d, "To"), *b = sfield(d, "Body");
            if (sname(fr, 1, &t) || (mp->from = sfind_car(s, t)) < 0) return sterr_name(err, es, "Map: From names no carrier", d, src, fr);
            if (sname(to, 1, &t) || (mp->to = sfind_car(s, t)) < 0) return sterr_name(err, es, "Map: To names no carrier", d, src, to);
            if (!b || b->n != 3 || b->items[1]->kind != SX_LIST || b->items[1]->n != 1 || b->items[1]->items[0]->kind != SX_SYM)
                return sfield(d, "Cases") || sfield(d, "Parameters") || sfield(d, "Table") || sfield(d, "Choice") ? sterr_frag(err, es, "Map: expected (Body ($x) term)", d) : sterr(err, es, "Map: expected (Body ($x) term)", d);
            mp->var = b->items[1]->items[0]; mp->body = b->items[2]; s->nmap++;
        } else if (!strcmp(h, "Machine")) {
            if (s->nmach == 8) {   /* t-2026-11-27-mettadinc-engine-limits-unsupported: an engine limit, not a module error */
                int nm8 = 0; for (size_t j = 2; j < src->n; j++) if (sx_head_is(src->items[j], "Machine")) nm8++;
                char mb[96]; snprintf(mb, sizeof mb, "too many machines: the symbolic engine holds at most 8, the module declares %d", nm8);
                return sterr_frag(err, es, mb, d);
            }
            SMach *M = &s->mach[s->nmach]; snprintf(M->name, SYM_NM, "%s", nm);
            const Sx *st = sfield(d, "States");
            if (sname(st, 1, &t) || (M->states = sfind_car(s, t)) < 0) return sterr_name(err, es, "Machine: States names no carrier", d, src, st);
            for (size_t k = 2; k < d->n; k++) {
                const Sx *f = d->items[k]; int isobs = sx_head_is(f, "Observe"), isact = sx_head_is(f, "Action");
                if (!isobs && !isact) { if (sx_head_is(f, "States")) continue; return sterr_frag(err, es, "Machine field outside the M3 symbolic fragment", f); }
                const char *pn, *mn; int mi;
                if (f->n != 3 || sname(f, 1, &pn) || sname(f, 2, &mn) || (mi = sfind_map(s, mn)) < 0 || strlen(pn) >= SYM_NM)
                    return sterr(err, es, "Machine: expected (Observe|Action port map)", f);
                if (s->car[s->map[mi].from].width != s->car[M->states].width || (isact && s->car[s->map[mi].to].width != s->car[M->states].width)) return sterr(err, es, "Machine: port map has the wrong carriers", f);
                SPort *P = isobs ? &M->obs[M->nobs] : &M->act[M->nact];
                if ((isobs ? M->nobs : M->nact) == SYM_MAXP) return sterr(err, es, "too many ports", f);
                snprintf(P->name, SYM_NM, "%s", pn); P->map = mi;
                if (isobs) M->nobs++; else M->nact++;
            }
            s->nmach++;
        } else {
            if (s->ndecl == 32) return sterr(err, es, "too many declarations", d);
            snprintf(s->decl[s->ndecl].name, SYM_NM, "%s", nm); s->decl[s->ndecl].form = d; s->ndecl++;
        }
    }
    return 0;
}

/* Compile map mi applied to the state variables xv (width = from-carrier width). */
static int sym_apply(DcBddMgr *bm, const SymMod *s, int mi, const DcBdd *xv, SymVal *o, char *err, size_t es) {
    const SMap *mp = &s->map[mi];
    SymCtx c = { bm, mp->var->text, xv, s->car[mp->from].width, err, es };
    { int r = sym_term(&c, mp->body, o); if (r) return r < -1 ? -2 : -1; }   /* -2: outside the symbolic fragment (Unsupported) */
    widen(o, s->car[mp->to].width);
    if (o->w != s->car[mp->to].width) { snprintf(err, es, "Map %s: Body width %d does not match carrier %s", mp->name, o->w, s->car[mp->to].name); return -1; }
    return 0;
}

/* ---- part 3: reachability with words, block-partition obligations (BDD candidate) ---- */
#define SYM_REACH_MAX 65536
#define SYM_MAXB 32
typedef struct { uint64_t w; int parent, act; } RNode;
typedef struct { DcBddMgr *bm; int W; DcBdd xv[SYM_MAXW]; } SymEnv;
typedef struct { const char *obl; uint64_t wit; char what[160]; } SymFail;

static int senv_init(SymEnv *e, int W) {
    memset(e, 0, sizeof *e);
    if (!(e->bm = dc_bdd_new(W))) return -1;
    e->W = W; for (int i = 0; i < W; i++) e->xv[i] = dc_bdd_var(e->bm, i);
    return 0;
}
static DcBdd word_bdd(SymEnv *e, uint64_t w) {
    DcBdd r = 1;
    for (int i = e->W - 1; i >= 0; i--) r = dc_bdd_and(e->bm, r, ((w >> i) & 1) ? e->xv[i] : dc_bdd_not(e->bm, e->xv[i]));
    return r;
}
static uint64_t sv_eval(SymEnv *e, const SymVal *v, uint64_t w) {
    uint64_t r = 0;
    for (int k = 0; k < v->w; k++) if (dc_bdd_eval(e->bm, v->b[k], w)) r |= (uint64_t)1 << k;
    return r;
}
static int mach_acts(SymEnv *e, const SymMod *S, const SMach *M, SymVal *av, char *err, size_t es) {
    for (int a = 0; a < M->nact; a++) { int r = sym_apply(e->bm, S, M->act[a].map, e->xv, &av[a], err, es); if (r) return r; }   /* -1 invalid, -2 fragment */
    return 0;
}
/* Forward closure of {start} under the actions, by breadth-first search on concrete
 * words; every word keeps its parent and action, so each has a reachability witness. */
/* maxdepth >= 0: expand only words fewer than maxdepth actions from start (a (Budget (Unrollings k)) search).
 * keep: on overflow return -3 with the words found so far in out and nout (a sound under-approximation of the
 * reachable set, each word with its shortest path); otherwise -2 as before. */
static int sym_reach(SymEnv *e, const SymVal *av, int nact, uint64_t start, int maxdepth, int keep, RNode **out, int *nout, char *err, size_t es) {
    if (e->W < 64 && (start >> e->W)) { snprintf(err, es, "initial word outside the width"); return -1; }
    size_t hc = 2 * SYM_REACH_MAX; int *ht = malloc(hc * sizeof *ht); RNode *nd = malloc(SYM_REACH_MAX * sizeof *nd);
    if (!ht || !nd) { free(ht); free(nd); snprintf(err, es, "out of memory"); return -2; }
    for (size_t i = 0; i < hc; i++) ht[i] = -1;
#define RFIND(word, slot) do { slot = (size_t)(((word) * 0x9E3779B97F4A7C15ULL) >> 40) & (hc - 1); \
        while (ht[slot] >= 0 && nd[ht[slot]].w != (word)) slot = (slot + 1) & (hc - 1); } while (0)
    size_t sl; RFIND(start, sl); nd[0] = (RNode){ start, -1, -1 }; ht[sl] = 0; int n = 1;
    int lend = 1, depth = 0, trunc = 0;
    for (int q = 0; q < n; q++) {
        if (q == lend) { depth++; lend = n; }
        if (maxdepth >= 0 && depth >= maxdepth) { trunc = 1; break; }
        for (int a = 0; a < nact; a++) {
            uint64_t w = sv_eval(e, &av[a], nd[q].w);
            RFIND(w, sl);
            if (ht[sl] >= 0) continue;
            if (n == SYM_REACH_MAX) {
                free(ht); snprintf(err, es, "reachable set exceeds %d words", SYM_REACH_MAX);
                if (keep) { *out = nd; *nout = n; return -3; }
                free(nd); return -2;
            }
            nd[n] = (RNode){ w, q, a }; ht[sl] = n++;
        }
    }
#undef RFIND
    free(ht); *out = nd; *nout = n; return trunc && keep ? -4 : 0;
}

/* 1: all obligations hold (BDD candidate); 0: refuted (*f); -1: invalid input (err); -2: BDD limit. */
/* 1 when partition bp has a Successor naming action an explicitly (then Any does not cover it) */
static int succ_named(const Sx *bp, const char *an) {
    for (size_t k = 2; k < bp->n; k++) { const Sx *s = bp->items[k];
        if (sx_head_is(s, "Successor") && s->n == 4 && s->items[1]->kind == SX_SYM && !strcmp(s->items[1]->text, an)) return 1; }
    return 0;
}
static int sym_check_partition(SymEnv *e, const SymMod *S, const SMach *M, const SymVal *av, const Sx *bp, DcBdd C,
                               SymFail *f, char *err, size_t es) {
    DcBddMgr *bm = e->bm;
    const char *bn[SYM_MAXB]; DcBdd B[SYM_MAXB]; uint64_t rep[SYM_MAXB]; int nb = 0, succ[SYM_MAXB][SYM_MAXP];
    for (int i = 0; i < SYM_MAXB; i++) for (int a = 0; a < SYM_MAXP; a++) succ[i][a] = -1;
    for (size_t k = 2; k < bp->n; k++) {
        const Sx *b = bp->items[k];
        if (!sx_head_is(b, "Block")) continue;
        const Sx *bd = b->n == 4 ? b->items[2] : NULL;
        if (nb == SYM_MAXB || !bd || b->items[1]->kind != SX_SYM || !sx_head_is(bd, "Body") || bd->n != 3 || bd->items[1]->kind != SX_LIST
            || bd->items[1]->n != 1 || bd->items[1]->items[0]->kind != SX_SYM || !lit_of(b->items[3], &rep[nb]))
            return sterr(err, es, "expected (Block Name (Body ($x) predicate) representative)", b);
        if (e->W < 64 && (rep[nb] >> e->W)) return sterr(err, es, "representative outside the word width", b);
        SymCtx c = { bm, bd->items[1]->items[0]->text, e->xv, e->W, err, es };
        SymVal v; { int r = sym_term(&c, bd->items[2], &v); if (r) return r < -1 ? -3 : -1; } if (to_bool(&c, &v, bd->items[2])) return -1;
        bn[nb] = b->items[1]->text; B[nb++] = v.b[0];
    }
    if (!nb) return sterr(err, es, "BlockPartition has no blocks", bp);
    for (size_t k = 2; k < bp->n; k++) {
        const Sx *s = bp->items[k]; int a = -1, i = -1, j = -1;
        if (!sx_head_is(s, "Successor")) continue;
        if (s->n != 4 || s->items[1]->kind != SX_SYM || s->items[2]->kind != SX_SYM || s->items[3]->kind != SX_SYM)
            return sterr(err, es, "expected (Successor action from to)", s);
        if (sx_is_sym(s->items[1], "Any")) {   /* Families constant Any: every action of the machine not named by its own Successor */
            for (int t = 0; t < nb; t++) { if (!strcmp(bn[t], s->items[2]->text)) i = t; if (!strcmp(bn[t], s->items[3]->text)) j = t; }
            if (i < 0 || j < 0) return sterr(err, es, "Successor names no block", s);
            for (int t = 0; t < M->nact; t++) if (succ[i][t] < 0) succ[i][t] = j;
            continue;
        }
        for (int t = 0; t < M->nact; t++) if (!strcmp(M->act[t].name, s->items[1]->text)) a = t;
        for (int t = 0; t < nb; t++) { if (!strcmp(bn[t], s->items[2]->text)) i = t; if (!strcmp(bn[t], s->items[3]->text)) j = t; }
        if (a < 0 || i < 0 || j < 0) return sterr(err, es, "Successor names no action or block", s);
        succ[i][a] = j;
    }
    for (int i = 0; i < nb; i++) for (int a = 0; a < M->nact; a++)
        if (succ[i][a] < 0) { snprintf(err, es, "no Successor for block %s under action %s", bn[i], M->act[a].name); return -1; }
    uint64_t w; DcBdd D;
#define FAILW(o, wd, ...) do { if (dc_bdd_failed(bm)) return -2; f->obl = o; f->wit = (wd); snprintf(f->what, sizeof f->what, __VA_ARGS__); return 0; } while (0)
    DcBdd U = 0; for (int i = 0; i < nb; i++) U = dc_bdd_or(bm, U, B[i]);
    D = dc_bdd_and(bm, C, dc_bdd_not(bm, U));
    if (dc_bdd_min_word(bm, D, &w)) FAILW("Coverage", w, "word %llu is in no block", (unsigned long long)w);
    for (int i = 0; i < nb; i++) for (int j = i + 1; j < nb; j++) {
        D = dc_bdd_and(bm, C, dc_bdd_and(bm, B[i], B[j]));
        if (dc_bdd_min_word(bm, D, &w)) FAILW("Disjointness", w, "word %llu is in blocks %s and %s", (unsigned long long)w, bn[i], bn[j]);
    }
    if (dc_bdd_failed(bm)) return -2;
    for (int i = 0; i < nb; i++)
        if (!dc_bdd_eval(bm, C, rep[i]) || !dc_bdd_eval(bm, B[i], rep[i]))
            FAILW("Membership", rep[i], "representative %llu of block %s is outside %s", (unsigned long long)rep[i], bn[i], dc_bdd_eval(bm, C, rep[i]) ? "the block" : "the scope");
    for (int p = 0; p < M->nobs; p++) {
        SymVal ob; { int r = sym_apply(bm, S, M->obs[p].map, e->xv, &ob, err, es); if (r) return r == -2 ? -3 : -1; }
        for (int i = 0; i < nb; i++) {
            uint64_t t = sv_eval(e, &ob, rep[i]);
            for (int k = 0; k < ob.w; k++) {
                DcBdd diff = ((t >> k) & 1) ? dc_bdd_not(bm, ob.b[k]) : ob.b[k];
                D = dc_bdd_and(bm, C, dc_bdd_and(bm, B[i], diff));
                if (dc_bdd_min_word(bm, D, &w)) FAILW("Constancy", w, "observation %s at word %llu differs from representative of block %s", M->obs[p].name, (unsigned long long)w, bn[i]);
            }
        }
    }
    for (int i = 0; i < nb; i++) for (int a = 0; a < M->nact; a++) {
        DcBdd post = dc_bdd_compose(bm, B[succ[i][a]], av[a].b);
        D = dc_bdd_and(bm, C, dc_bdd_and(bm, B[i], dc_bdd_not(bm, post)));
        if (dc_bdd_min_word(bm, D, &w)) FAILW("Stability", w, "action %s takes word %llu of block %s outside block %s", M->act[a].name, (unsigned long long)w, bn[i], bn[succ[i][a]]);
    }
#undef FAILW
    return dc_bdd_failed(bm) ? -2 : 1;
}

/* Concrete replay of a refutation, independent of the BDD path: the blocks,
 * observations, actions and successors are re-read and evaluated on plain words. */
static int cmap(const SymMod *S, int mi, uint64_t x, uint64_t *out) {
    const SMap *mp = &S->map[mi]; uint64_t v; int w, tw = S->car[mp->to].width;
    if (sym_ceval(mp->body, mp->var->text, x, S->car[mp->from].width, &v, &w)) return -1;
    if ((w >= 0 && w != tw) || (v & ~cmask(tw))) return -1;
    *out = v; return 0;
}
static int cblock(const Sx *b, uint64_t x, int W) {
    const Sx *bd = b->items[2]; uint64_t v; int w;
    if (sym_ceval(bd->items[2], bd->items[1]->items[0]->text, x, W, &v, &w) || v > 1) return -1;
    return (int)v;
}
static int sym_replay(const SymMod *S, const SMach *M, const Sx *bp, const RNode *nd, int nn, const SymFail *f) {
    int W = S->car[M->states].width, nb = 0, hits = 0, hi = -1; uint64_t x = f->wit, rp[SYM_MAXB];
    const Sx *bl[SYM_MAXB]; int mem[SYM_MAXB];
    int insc = W >= 64 || !(x >> W);
    if (nd) { insc = 0; for (int k = 0; k < nn; k++) if (nd[k].w == x) insc = 1; }
    for (size_t k = 2; k < bp->n && nb < SYM_MAXB; k++) {
        const Sx *b = bp->items[k];
        if (!sx_head_is(b, "Block")) continue;
        if (!lit_of(b->items[3], &rp[nb])) return 0;
        bl[nb] = b; if ((mem[nb] = cblock(b, x, W)) < 0) return 0;
        if (mem[nb]) { hits++; hi = nb; }
        nb++;
    }
    if (!strcmp(f->obl, "Coverage")) return insc && hits == 0;
    if (!strcmp(f->obl, "Disjointness")) return insc && hits >= 2;
    if (!strcmp(f->obl, "Membership")) { for (int k = 0; k < nb; k++) if (rp[k] == x && (!insc || !mem[k])) return 1; return 0; }
    if (!insc || hits != 1) return 0;
    if (!strcmp(f->obl, "Constancy")) {
        for (int p = 0; p < M->nobs; p++) { uint64_t o1, o2;
            if (cmap(S, M->obs[p].map, x, &o1) || cmap(S, M->obs[p].map, rp[hi], &o2)) return 0;
            if (o1 != o2) return 1; }
        return 0;
    }
    if (!strcmp(f->obl, "Stability")) {
        for (int a = 0; a < M->nact; a++) {
            uint64_t y; if (cmap(S, M->act[a].map, x, &y)) return 0;
            for (size_t k = 2; k < bp->n; k++) {
                const Sx *sc = bp->items[k];
                if (!sx_head_is(sc, "Successor") || sc->n != 4 || (strcmp(sc->items[1]->text, M->act[a].name) && !(sx_is_sym(sc->items[1], "Any") && !succ_named(bp, M->act[a].name))) || strcmp(sc->items[2]->text, bl[hi]->items[1]->text)) continue;
                for (int j = 0; j < nb; j++) if (!strcmp(bl[j]->items[1]->text, sc->items[3]->text)) { int r = cblock(bl[j], y, W); if (r == 0) return 1; }
            }
        }
        return 0;
    }
    return 0;
}

/* ---- part 6b: checked proofs (CNF -> CaDiCaL LRAT -> cake_lpr), bound to the CNF sha256 ---- */
static const char *penv(const char *k) { const char *v = getenv(k); return v && *v ? v : NULL; }
static int file_sha(const char *path, char *dg) {
    FILE *f = fopen(path, "rb"); if (!f) return -1;
    fseek(f, 0, SEEK_END); long n = ftell(f); rewind(f);
    char *b = malloc(n > 0 ? (size_t)n : 1); if (!b) { fclose(f); return -1; }
    size_t got = fread(b, 1, (size_t)n, f); fclose(f);
    if (got != (size_t)n) { free(b); return -1; }
    dc_sha256_hex(b, got, dg); free(b); return 0;
}
static int sym_run(char *const argv[], const char *out) {
    pid_t p = fork();
    if (p < 0) return -1;
    if (p == 0) {
        int fd = open(out ? out : "/dev/null", O_WRONLY | O_CREAT | O_TRUNC, 0600);
        if (fd >= 0) { dup2(fd, 1); dup2(fd, 2); close(fd); }
        execv(argv[0], argv); _exit(127);
    }
    int st; if (waitpid(p, &st, 0) < 0) return -1;
    return WIFEXITED(st) ? WEXITSTATUS(st) : -1;
}
/* Pin check (spec 15.3, review 1 F4), once per process: the solver must report
 * version 3.0.1; the sha256 of both binaries is recorded in every Proof form and,
 * when DCALC_CADICAL_SHA256 / DCALC_CAKE_LPR_SHA256 are set, must match them.
 * A failed check means no proof backend: answers stay Conditional. */
static char sym_sol_sha[65], sym_chk_sha[65], sym_be_why[256];
static int sym_be_state;   /* 0 unknown, 1 ok, -1 refused */
static int sym_backend_ok(const char *cad, const char *cake, const char *d) {
    if (sym_be_state) return sym_be_state > 0;
    sym_be_state = -1;
    char vf[600], buf[256] = {0}; snprintf(vf, sizeof vf, "%s/version.out", d);
    char *av[] = { (char *)cad, "--version", NULL };
    int r = sym_run(av, vf);
    FILE *f = fopen(vf, "rb"); if (f) { size_t k = fread(buf, 1, sizeof buf - 1, f); buf[k] = 0; fclose(f); }
    unlink(vf);
    if (r != 0 || strncmp(buf, "3.0.1", 5) || (buf[5] && buf[5] != '\n' && buf[5] != ' ')) {
        snprintf(sym_be_why, sizeof sym_be_why, "solver is not the pinned CaDiCaL 3.0.1 (--version gave '%.20s')", buf); return 0; }
    if (file_sha(cad, sym_sol_sha) || file_sha(cake, sym_chk_sha)) {
        snprintf(sym_be_why, sizeof sym_be_why, "cannot hash the solver or checker binary"); return 0; }
    const char *ps = penv("DCALC_CADICAL_SHA256"), *pc = penv("DCALC_CAKE_LPR_SHA256");
    /* review-fixes D2 (trust boundary, fail closed): without a sha256 pin for both the solver and
     * the checker, any binary printing "s VERIFIED UNSAT" could make a claim Checked.  Unpinned
     * means no proof backend, so symbolic claims stay Conditional (never Checked). */
    if (!ps || !*ps || !pc || !*pc) { snprintf(sym_be_why, sizeof sym_be_why, "proof backend not pinned: DCALC_CADICAL_SHA256 and DCALC_CAKE_LPR_SHA256 must both be set"); return 0; }
    if (ps && strcmp(ps, sym_sol_sha)) { snprintf(sym_be_why, sizeof sym_be_why, "solver binary sha256 differs from DCALC_CADICAL_SHA256"); return 0; }
    if (pc && strcmp(pc, sym_chk_sha)) { snprintf(sym_be_why, sizeof sym_be_why, "checker binary sha256 differs from DCALC_CAKE_LPR_SHA256"); return 0; }
    sym_be_state = 1; return 1;
}
/* Asserts goal (the negated obligation) and asks for a checked refutation.
 * 1: UNSAT, proof replayed by cake_lpr on the hashed CNF; 0: solver says SAT;
 * -1: no backend or a pipeline failure (why).  dg receives the CNF sha256. */
static int sym_prove(Cnf *c, int goal, char *dg, char *why, size_t ws) {
    const char *cad = penv("DCALC_CADICAL"), *cake = penv("DCALC_CAKE_LPR"), *dir = penv("DCALC_PROOF_DIR");
    dg[0] = 0;
    if (!cad || !cake) { snprintf(why, ws, "no proof backend configured (DCALC_CADICAL, DCALC_CAKE_LPR)"); return -1; }
    cnf_add(c, goal, 0, 0);
    if (c->bad) { snprintf(why, ws, "out of memory building the CNF"); return -1; }
    char d[512], cf[600], lf[600], of[600];
    snprintf(d, sizeof d, "%s/dcalc-proof-XXXXXX", dir ? dir : "/tmp");
    if (!mkdtemp(d)) { snprintf(why, ws, "cannot create a proof directory"); return -1; }
    if (!sym_backend_ok(cad, cake, d)) { snprintf(why, ws, "%.150s", sym_be_why); rmdir(d); return -1; }
    snprintf(cf, sizeof cf, "%s/ob.cnf", d); snprintf(lf, sizeof lf, "%s/ob.lrat", d); snprintf(of, sizeof of, "%s/check.out", d);
    int rc = -1; FILE *f = fopen(cf, "w");
    if (!f) { snprintf(why, ws, "cannot write the CNF"); goto done; }
    fprintf(f, "p cnf %d %zu\n", c->nv, c->ncl);
    for (size_t i = 0; i < c->n; i++) { if (c->cl[i]) fprintf(f, "%d ", c->cl[i]); else fputs("0\n", f); }
    if (fclose(f) || file_sha(cf, dg)) { snprintf(why, ws, "cannot write the CNF"); goto done; }
    {
        char *av[] = { (char *)cad, "-q", "--no-binary", "--lrat", cf, lf, NULL };
        int r = sym_run(av, NULL);
        if (r == 10) { rc = 0; snprintf(why, ws, "solver found the obligation satisfiable"); goto done; }
        if (r != 20) { snprintf(why, ws, "solver exit %d", r); goto done; }
    }
    {
        char *av[] = { (char *)cake, cf, lf, NULL };
        int r = sym_run(av, of); char buf[4096] = {0}, dg2[65];
        FILE *o = fopen(of, "rb"); if (o) { size_t k = fread(buf, 1, sizeof buf - 1, o); buf[k] = 0; fclose(o); }
        if (r != 0 || !strstr(buf, "s VERIFIED UNSAT")) { snprintf(why, ws, "cake_lpr did not verify the proof (exit %d)", r); goto done; }
        if (file_sha(cf, dg2) || strcmp(dg, dg2)) { snprintf(why, ws, "CNF changed during checking"); goto done; }
        rc = 1;
        /* review 1 F4b: keep the checked artifacts, content-addressed by the CNF sha256,
         * so an independent replay can re-run the checker on them. */
        const char *ps = penv("DCALC_PROOF_STORE");
        if (ps) {
            char sa[800], sb[800]; mkdir(ps, 0700);
            snprintf(sa, sizeof sa, "%.700s/%.64s.cnf", ps, dg); snprintf(sb, sizeof sb, "%.700s/%.64s.lrat", ps, dg);
            if (rename(cf, sa) || rename(lf, sb)) { rc = -1; snprintf(why, ws, "cannot store the proof in DCALC_PROOF_STORE"); }
        }
    }
done:
    if (!penv("DCALC_PROOF_KEEP")) { unlink(cf); unlink(lf); unlink(of); rmdir(d); }
    return rc;
}

static int cnf_map(Cnf *c, const SymMod *S, int mi, const int *vec, CVal *o) {
    const SMap *mp = &S->map[mi]; CCtx x = { c, mp->var->text, vec, S->car[mp->from].width };
    if (cnf_term(&x, mp->body, o)) return -1;
    cwiden(&x, o, S->car[mp->to].width);
    return o->w == S->car[mp->to].width ? 0 : -1;
}
static int cnf_block(Cnf *c, const Sx *b, const int *vec, int W, int *lit) {
    const Sx *bd = b->items[2]; CCtx x = { c, bd->items[1]->items[0]->text, vec, W }; CVal v;
    if (cnf_term(&x, bd->items[2], &v) || cbool(&x, &v)) return -1;
    *lit = v.b[0]; return 0;
}
/* goal = C(x) and (some universal obligation fails at x).  Membership is concrete. */
/* CNF of the induction scope I at word vector v (see sym_induct): the Invariant map, else the union of the blocks. */
static int cnf_scope(Cnf *c, const SymMod *S, const Sx *bp, const int *v, int W, int *out) {
    const Sx *iv = sfield(bp, "Invariant");
    if (iv) {
        const char *in; int mi; CVal ob;
        if (iv->n != 2 || sname(iv, 1, &in) || (mi = sfind_map(S, in)) < 0 || cnf_map(c, S, mi, v, &ob) || ob.w != 1) return -1;
        *out = ob.b[0]; return 0;
    }
    int u = -c->tru;
    for (size_t k = 2; k < bp->n; k++) {
        int b; if (!sx_head_is(bp->items[k], "Block")) continue;
        if (cnf_block(c, bp->items[k], v, W, &b)) return -1;
        u = cnf_or(c, u, b);
    }
    *out = u; return 0;
}
static int sym_cnf_partition(Cnf *c, const SymMod *S, const SMach *M, const Sx *bp, const RNode *nd, int nn,
                             int sel, int *nobl, const char **oname, int *goal, const SMach *R) {   /* R != NULL, nd == NULL: induction scope over the actions of R */   /* sel < 0: all obligations */
    int W = S->car[M->states].width, xv[SYM_MAXW], nb = 0, Bl[SYM_MAXB]; const Sx *bl[SYM_MAXB]; uint64_t rp[SYM_MAXB];
    for (int i = 0; i < W; i++) xv[i] = i + 1;
    if (cnf_init(c, W)) return -1;
    int T = c->tru, C = T, viol = -T, U = -T;
    int oi = 0; const char *on = "All";
#define OBL(name, t) do { int t_ = (t); if (sel < 0 || sel == oi) { viol = cnf_or(c, viol, t_); if (sel >= 0) on = (name); } oi++; } while (0)
    if (nd) { C = -T; for (int k = 0; k < nn; k++) { int e = T; for (int i = 0; i < W; i++) e = cnf_and(c, e, ((nd[k].w >> i) & 1) ? xv[i] : -xv[i]); C = cnf_or(c, C, e); } }
    if (!nd && R && cnf_scope(c, S, bp, xv, W, &C)) return -1;
    for (size_t k = 2; k < bp->n; k++) {
        const Sx *b = bp->items[k];
        if (!sx_head_is(b, "Block")) continue;
        if (nb == SYM_MAXB || !lit_of(b->items[3], &rp[nb]) || cnf_block(c, b, xv, W, &Bl[nb])) return -1;
        bl[nb++] = b;
    }
    for (int i = 0; i < nb; i++) U = cnf_or(c, U, Bl[i]);
    OBL("Coverage", -U);
    for (int i = 0; i < nb; i++) for (int j = i + 1; j < nb; j++) OBL("Disjointness", cnf_and(c, Bl[i], Bl[j]));
    for (int p = 0; p < M->nobs; p++) {
        CVal ob; if (cnf_map(c, S, M->obs[p].map, xv, &ob)) return -1;
        for (int i = 0; i < nb; i++) {
            uint64_t t; if (cmap(S, M->obs[p].map, rp[i], &t)) return -1;
            int diff = -T; for (int k = 0; k < ob.w; k++) diff = cnf_or(c, diff, ((t >> k) & 1) ? -ob.b[k] : ob.b[k]);
            OBL("Constancy", cnf_and(c, Bl[i], diff));
        }
    }
    for (int a = 0; a < M->nact; a++) {
        CVal y; if (cnf_map(c, S, M->act[a].map, xv, &y)) return -1;
        for (size_t k = 2; k < bp->n; k++) {
            const Sx *sc = bp->items[k]; int i = -1, j = -1, by;
            if (!sx_head_is(sc, "Successor") || sc->n != 4 || (strcmp(sc->items[1]->text, M->act[a].name) && !(sx_is_sym(sc->items[1], "Any") && !succ_named(bp, M->act[a].name)))) continue;
            for (int t = 0; t < nb; t++) { if (!strcmp(bl[t]->items[1]->text, sc->items[2]->text)) i = t; if (!strcmp(bl[t]->items[1]->text, sc->items[3]->text)) j = t; }
            if (i < 0 || j < 0 || cnf_block(c, bl[j], y.b, W, &by)) return -1;
            OBL("Stability", cnf_and(c, Bl[i], -by));
        }
    }
    if (!nd && R)   /* induction scope: every action of the reach machine keeps I */
        for (int a = 0; a < R->nact; a++) {
            CVal y; int iy;
            if (cnf_map(c, S, R->act[a].map, xv, &y) || cnf_scope(c, S, bp, y.b, W, &iy)) return -1;
            OBL("Consecution", -iy);
        }
#undef OBL
    *nobl = oi; *oname = on;
    *goal = cnf_and(c, C, viol);
    return c->bad ? -1 : 0;
}

/* A decision-diagram answer alone is a candidate (spec 6.2): until its obligations
 * are replayed by a checked proof it is Conditional on the trusted backend. */
static void sym_set_conditional(Sx *res, const char *digest) {
    Sx *st = sx_find(res, "Status", 1);
    if (st && st->n == 2) { sx_free(st->items[1]); st->items[1] = dc_sym("Conditional"); }
    Sx *as = sx_find(res, "Assumptions", 1);
    if (as) sx_push(as, dc_form("TrustedBackend", dc_sym("dcalc-bdd"), dc_sym("m3"), dc_sym("BDD"), sx_str(digest), NULL));
    Sx *au = sx_find(res, "Assurance", 1);
    Sx *g = au ? sx_find(au, "Ground", 1) : NULL, *rp = au ? sx_find(au, "Replayed", 1) : NULL;
    if (g && g->n == 2) { sx_free(g->items[1]); g->items[1] = dc_sym("Exact"); }
    if (rp && rp->n == 2) { sx_free(rp->items[1]); rp->items[1] = dc_sym("False"); }
}
static Sx *sym_reach_words(const RNode *nd, int nn, const SMach *R) {
    Sx *l = dc_form("Words", NULL);
    for (int k = 0; k < nn; k++) {
        int path[64], np = 0;
        for (int x = k; nd[x].parent >= 0 && np < 64; x = nd[x].parent) path[np++] = nd[x].act;
        Sx *pa = dc_form("Path", NULL);
        for (int t = np - 1; t >= 0; t--) sx_push(pa, dc_sym(R->act[path[t]].name));
        char wb[32]; snprintf(wb, sizeof wb, "%llu", (unsigned long long)nd[k].w);
        sx_push(l, dc_form("Word", dc_sym(wb), pa, NULL));
    }
    return l;
}

/* Induction scope of a BlockPartition on a reach carrier (doc03 s4.5): I = (Invariant map) when given, else the
 * union of the blocks.  1: start in I and I closed under every action of the reach machine (*I set);
 * 0: not inductive, *cti = least counterexample word (*cta = its action, -1 when start is outside I); <0 error. */
static int sym_induct(SymEnv *e, const SymMod *S, const Sx *bp, const SymVal *rav, int nact, uint64_t start,
                      DcBdd *I, uint64_t *cti, int *cta, char *err, size_t es) {
    DcBddMgr *bm = e->bm; DcBdd J = 0; const Sx *iv = sfield(bp, "Invariant");
    if (iv) {
        const char *in; int mi; SymVal v;
        if (iv->n != 2 || sname(iv, 1, &in) || (mi = sfind_map(S, in)) < 0) return sterr(err, es, "expected (Invariant map)", iv);
        { int r = sym_apply(bm, S, mi, e->xv, &v, err, es); if (r) return r == -2 ? -3 : -1; }
        if (v.w != 1) return sterr(err, es, "the Invariant map must be Bool-valued", iv);
        J = v.b[0];
    } else
        for (size_t k = 2; k < bp->n; k++) {
            const Sx *b = bp->items[k], *bd = sx_head_is(b, "Block") && b->n == 4 ? b->items[2] : NULL;
            if (!sx_head_is(b, "Block")) continue;
            if (!bd || !sx_head_is(bd, "Body") || bd->n != 3 || bd->items[1]->kind != SX_LIST || bd->items[1]->n != 1 || bd->items[1]->items[0]->kind != SX_SYM)
                return sterr(err, es, "expected (Block Name (Body ($x) predicate) representative)", b);
            SymCtx c = { bm, bd->items[1]->items[0]->text, e->xv, e->W, err, es };
            SymVal v; { int r = sym_term(&c, bd->items[2], &v); if (r) return r < -1 ? -3 : -1; } if (to_bool(&c, &v, bd->items[2])) return -1;
            J = dc_bdd_or(bm, J, v.b[0]);
        }
    if (!dc_bdd_eval(bm, J, start)) { *cti = start; *cta = -1; return 0; }
    int found = 0;
    for (int a = 0; a < nact; a++) {
        DcBdd D = dc_bdd_and(bm, J, dc_bdd_not(bm, dc_bdd_compose(bm, J, rav[a].b)));   /* x in I, a(x) outside I */
        uint64_t w;
        if (dc_bdd_min_word(bm, D, &w) && (!found || w < *cti)) { *cti = w; *cta = a; found = 1; }
    }
    if (dc_bdd_failed(bm)) return -2;
    if (found) return 0;
    *I = J; return 1;
}
static Sx *sym_req_partition(DcModule *m, const SymMod *S, const Sx *q) {
    char err[256]; const char *pn, *mn, *cn; const Sx *of = (q->n == 3 || q->n == 4) ? q->items[2] : NULL;
    long budget = -1;
    if (q->n == 4) {   /* (Budget (Unrollings k)), doc03 s4.5: the bounded search run after induction fails */
        const Sx *bu = q->items[3]; uint64_t k;
        if (!sx_head_is(bu, "Budget") || bu->n != 2 || bu->items[1]->kind != SX_LIST)
            return dc_invalid(m, "CheckBlockPartition: expected (CheckBlockPartition Partition (Of Machine) (Budget ..))");
        if (!sx_head_is(bu->items[1], "Unrollings") || bu->items[1]->n != 2 || !lit_of(bu->items[1]->items[1], &k) || k > 1000000)
            return dc_unsupported(m, "CheckBlockPartition: only (Budget (Unrollings k)) is supported by the symbolic engine");
        budget = (long)k;
    }
    if (sname(q, 1, &pn) || !of || !sx_head_is(of, "Of") || sname(of, 1, &mn))
        return dc_invalid(m, "CheckBlockPartition: expected (CheckBlockPartition Partition (Of Machine))");
    const Sx *bp = sfind_decl(S, pn); int mi = sfind_mach(S, mn), ci;
    if (!bp || !sx_head_is(bp, "BlockPartition")) return dc_invalid(m, "CheckBlockPartition: %s names no BlockPartition", pn);
    if (mi < 0) return dc_invalid(m, "CheckBlockPartition: %s names no machine", mn);
    const SMach *M = &S->mach[mi];
    if (sname(sfield(bp, "On"), 1, &cn) || (ci = sfind_car(S, cn)) < 0) return dc_invalid(m, "BlockPartition %s: (On carrier) missing", pn);
    if (S->car[ci].width != S->car[M->states].width) return dc_invalid(m, "BlockPartition %s: carrier width differs from machine states", pn);
    SymEnv E; if (senv_init(&E, S->car[ci].width)) return dc_unsupported(m, "CheckBlockPartition: out of memory");
    SymVal av[SYM_MAXP]; DcBdd C = 1; int nn = 0, rc; SymFail f; RNode *nd = NULL; const SMach *R = NULL;
    int partial = 0, ind = 0; SymFail fi; memset(&fi, 0, sizeof fi);
    { int r = mach_acts(&E, S, M, av, err, sizeof err); if (r) { dc_bdd_free(E.bm); return r == -2 ? dc_unsupported(m, "CheckBlockPartition: %s", err) : dc_invalid(m, "CheckBlockPartition: %s", err); } }
    if (S->car[ci].reach) {
        const Sx *rf = S->car[ci].reach; int ri = sfind_mach(S, rf->items[1]->text); uint64_t st; SymVal rav[SYM_MAXP];
        if (ri < 0 || !lit_of(rf->items[2]->items[1], &st)) { dc_bdd_free(E.bm); return dc_invalid(m, "carrier %s: bad (Reach Machine (From word))", cn); }
        R = &S->mach[ri];
        if (mach_acts(&E, S, R, rav, err, sizeof err)) { dc_bdd_free(E.bm); return dc_unsupported(m, "CheckBlockPartition: reach scope %s: %s", cn, err); }
        rc = sym_reach(&E, rav, R->nact, st, budget >= 0 ? (int)budget : -1, 1, &nd, &nn, err, sizeof err);
        if (rc == -3 || rc == -4) partial = rc;
        else if (rc) { free(nd); dc_bdd_free(E.bm); return dc_unsupported(m, "CheckBlockPartition: reach scope %s: %s", cn, err); }
        C = 0; for (int k = 0; k < nn; k++) C = dc_bdd_or(E.bm, C, word_bdd(&E, nd[k].w));
        if (partial) {
            /* The explored words are a sound under-approximation of the scope.  Induction first (doc03 s4.5):
             * I = the partition's Invariant, else the union of its blocks; when start lies in I and every action of
             * the reach machine maps I into I, I contains the reach scope, and the partition checked on I holds on
             * it.  Each representative must still be reachable (among the explored words). */
            int repok = 1; char ei[256]; uint64_t cti = 0; int cta = -1; DcBdd I = 1;
            for (size_t k = 2; k < bp->n; k++) {
                const Sx *b2 = bp->items[k]; uint64_t rw;
                if (sx_head_is(b2, "Block") && b2->n == 4 && lit_of(b2->items[3], &rw) && !dc_bdd_eval(E.bm, C, rw)) repok = 0;
            }
            int ir = repok ? sym_induct(&E, S, bp, rav, R->nact, st, &I, &cti, &cta, ei, sizeof ei) : 0;
            if (ir < 0) { free(nd); dc_bdd_free(E.bm); return ir == -1 ? dc_invalid(m, "CheckBlockPartition: %s", ei) : ir == -3 ? dc_unsupported(m, "CheckBlockPartition: %s", ei) : dc_unsupported(m, "CheckBlockPartition: BDD node limit reached"); }
            if (ir == 0 && repok) {
                fi.obl = cta < 0 ? "Initiation" : "Consecution"; fi.wit = cti;
                if (cta < 0) snprintf(fi.what, sizeof fi.what, "the initial word %llu is outside the induction scope", (unsigned long long)cti);
                else snprintf(fi.what, sizeof fi.what, "action %s takes word %llu of the induction scope outside it", R->act[cta].name, (unsigned long long)cti);
            } else if (ir == 0) { fi.obl = "Membership"; snprintf(fi.what, sizeof fi.what, "a representative is not among the explored words"); }
            else {
                int ri2 = sym_check_partition(&E, S, M, av, bp, I, &fi, ei, sizeof ei);
                if (ri2 < 0) { free(nd); dc_bdd_free(E.bm); return ri2 == -1 ? dc_invalid(m, "CheckBlockPartition: %s", ei) : ri2 == -3 ? dc_unsupported(m, "CheckBlockPartition: %s", ei) : dc_unsupported(m, "CheckBlockPartition: BDD node limit reached"); }
                if (ri2 > 0) { ind = 1; free(nd); nd = NULL; nn = 0; C = I; }
            }
        }
    }
    rc = sym_check_partition(&E, S, M, av, bp, C, &f, err, sizeof err);
    size_t nodes = dc_bdd_nodes(E.bm); dc_bdd_free(E.bm);
    sym_res_words = nn + (rc == 0); sym_res_nodes = nodes;
    for (size_t k = 2; k < bp->n; k++) if (sx_head_is(bp->items[k], "Block")) sym_res_words++;
    if (rc < 0) { free(nd); return rc == -1 ? dc_invalid(m, "CheckBlockPartition: %s", err) : rc == -3 ? dc_unsupported(m, "CheckBlockPartition: %s", err) : dc_unsupported(m, "CheckBlockPartition: BDD node limit reached"); }
    if (partial && !ind && rc > 0) {   /* not inductive, and no violation among the explored words */
        free(nd);
        char wb[32]; snprintf(wb, sizeof wb, "%llu", (unsigned long long)fi.wit);
        if (budget < 0)
            return dc_unsupported(m, "CheckBlockPartition: reach scope %s: reachable set exceeds %d words; the partition is not inductive on all words (%s at word %s) and the %d explored words show no violation",
                                  cn, SYM_REACH_MAX, fi.obl ? fi.obl : "?", wb, nn);
        DcScope sc = { "M3-SymbolicBitVector", -1, "", NULL };
        char kb[32], nb2[32]; snprintf(kb, sizeof kb, "%ld", budget); snprintf(nb2, sizeof nb2, "%d", nn);
        Sx *claim = dc_form("Claim", sx_copy(q), NULL);
        Sx *subj = dc_form("Subject", dc_form("BlockPartition", dc_sym(pn), NULL), dc_form("Machine", dc_sym(mn), NULL), NULL);
        Sx *val = dc_form("Value", dc_form("Partition", dc_sym(pn), NULL), NULL);
        Sx *ev = dc_form("Evidence", dc_form("CounterexampleToInduction", dc_form("Word", dc_sym(wb), NULL),
                         dc_form("Obligation", dc_sym(fi.obl ? fi.obl : "?"), NULL), dc_form("Detail", sx_str(fi.what), NULL), NULL),
                         dc_form("Search", dc_form("Unrollings", dc_sym(kb), NULL), dc_form("Configurations", dc_sym(nb2), NULL),
                                 dc_form("Complete", dc_sym(partial == -4 ? "True" : "False"), NULL), NULL), NULL);
        return dc_envelope_scoped(m, VERDICT_HOLDS, 0, claim, subj, val, ev,
                                  partial == -4 ? "no counterexample within the unrollings of the budget; the partition is not inductive"
                                                : "the search stopped at the word limit before the budget; the partition is not inductive", &sc);
    }
    /* obligation digest: partition text, machine, scope words */
    char *bt = sx_print(bp); size_t cap = strlen(bt) + 128 + (size_t)nn * 24, len; char *buf = malloc(cap), dg[65];
    len = (size_t)snprintf(buf, cap, "%s|%s|%s", bt, mn, nd ? "reach" : "all");
    for (int k = 0; k < nn; k++) len += (size_t)snprintf(buf + len, cap - len, ",%llu", (unsigned long long)nd[k].w);
    dc_sha256_hex(buf, len, dg); free(buf); free(bt);
    DcScope sc = { "M3-SymbolicBitVector", -1, "", NULL };
    Sx *claim = dc_form("Claim", sx_copy(q), NULL);
    Sx *subj = dc_form("Subject", dc_form("BlockPartition", dc_sym(pn), NULL), dc_form("Machine", dc_sym(mn), NULL), NULL);
    char nb[32]; snprintf(nb, sizeof nb, "%zu", nodes);
    Sx *res;
    Sx *wpath = NULL;
    if (partial && rc == 0) {   /* partial scope: report the violation nearest the start, the first explored word in breadth-first order */
        static const char *const OB[] = { "Coverage", "Disjointness", "Constancy", "Stability", 0 };
        int hitk = -1;
        for (int k = 0; k < nn && hitk < 0; k++)
            for (int o = 0; OB[o]; o++) {
                SymFail g = f; g.obl = OB[o]; g.wit = nd[k].w;
                if (sym_replay(S, M, bp, NULL, 0, &g)) { f = g; hitk = k; break; }
            }
        if (hitk >= 0) {
            int dp = 0; for (int k = hitk; nd[k].parent >= 0; k = nd[k].parent) dp++;
            int *pa = malloc((size_t)(dp + 1) * sizeof *pa), i = dp;
            for (int k = hitk; nd[k].parent >= 0; k = nd[k].parent) pa[--i] = nd[k].act;
            wpath = dc_form("Path", NULL);
            for (int k = 0; k < dp; k++) sx_push(wpath, dc_sym(R->act[pa[k]].name));
            free(pa);
            const char *lv = NULL;
            if (!strcmp(f.obl, "Stability")) {   /* name the action that takes the word out of its block */
                static SMach M1;
                for (int x = 0; x < M->nact && !lv; x++) { M1 = *M; M1.nact = 1; M1.act[0] = M->act[x]; if (sym_replay(S, &M1, bp, NULL, 0, &f)) lv = M->act[x].name; }
            }
            if (lv) snprintf(f.what, sizeof f.what, "word %llu, %d actions from the start, violates Stability: action %s leaves its block", (unsigned long long)f.wit, dp, lv);
            else snprintf(f.what, sizeof f.what, "word %llu, %d actions from the start, violates %s", (unsigned long long)f.wit, dp, f.obl);
        }
    }
    if (rc == 0) {
        char wb[32]; snprintf(wb, sizeof wb, "%llu", (unsigned long long)f.wit);
        Sx *val = dc_form("Value", dc_form("Refuted", dc_form("Obligation", dc_sym(f.obl), NULL), dc_form("Witness", dc_sym(wb), NULL), NULL), NULL);
        Sx *ev = dc_form("Evidence", dc_form("Witness", dc_form("Word", dc_sym(wb), NULL), dc_form("Obligation", dc_sym(f.obl), NULL), dc_form("Detail", sx_str(f.what), NULL), NULL), NULL);
        if (wpath) sx_push(ev->items[1], wpath);
        int rep_ok = sym_replay(S, M, bp, nd, nn, &f);   /* concrete evaluator, no BDDs */
        res = dc_envelope_scoped(m, VERDICT_FAILS, rep_ok, claim, subj, val, ev, rep_ok ? NULL : "witness did not replay on the concrete evaluator", &sc);
    } else {
        Sx *val = dc_form("Value", dc_form("Partition", dc_sym(pn), NULL), NULL);
        if (nd) sx_push(val, dc_form("ReachScope", dc_sym(cn), sym_reach_words(nd, nn, R), NULL));
        else if (ind) sx_push(val, dc_form("ReachScope", dc_sym(cn), dc_form("Inductive", sfield(bp, "Invariant") ? sx_copy(sfield(bp, "Invariant")) : dc_sym("UnionOfBlocks"), NULL), NULL));
        Sx *ev = dc_form("Evidence", dc_form("Certificate", dc_form("Kind", dc_sym("SymbolicPartition"), NULL),
                         dc_form("ObligationDigest", sx_str(dg), NULL), dc_form("BddNodes", dc_sym(nb), NULL), NULL), NULL);
        {   /* symbolic-partition certificate fields (Table 1): block predicates + representatives, successor map, invariant, reach words */
            Sx *cert = ev->items[1], *blocks = dc_form("Blocks", NULL), *succ = dc_form("SuccessorMap", NULL);
            for (size_t k = 2; k < bp->n; k++) {
                if (sx_head_is(bp->items[k], "Block")) sx_push(blocks, sx_copy(bp->items[k]));
                else if (sx_head_is(bp->items[k], "Successor")) sx_push(succ, sx_copy(bp->items[k]));
            }
            sx_push(cert, blocks); sx_push(cert, succ);
            if (nd) {
                Sx *inv = dc_form("Invariant", dc_form("Words", NULL), NULL);
                for (int k = 0; k < nn; k++) { char wb[32]; snprintf(wb, sizeof wb, "%llu", (unsigned long long)nd[k].w); sx_push(inv->items[1], dc_sym(wb)); }
                sx_push(cert, inv); sx_push(cert, dc_form("ReachWords", sym_reach_words(nd, nn, R), NULL));
            }
        }
        /* one checked proof per obligation (cert format: symbolic partition) */
        Cnf cn; int goal, pr = 1, nob = 1; char pdg[65] = "", why[160] = "proof not attempted"; Sx *proofs = dc_form("Proofs", NULL);
        for (int ob = 0; ob < nob && pr == 1; ob++) {
            const char *on = "?"; int r1;
            memset(&cn, 0, sizeof cn);
            if (sym_cnf_partition(&cn, S, M, bp, nd, nn, ob, &nob, &on, &goal, ind ? R : NULL) != 0) { pr = -1; snprintf(why, sizeof why, "CNF generation failed"); }
            else if ((r1 = sym_prove(&cn, goal, pdg, why, sizeof why)) != 1) pr = r1;
            else sx_push(proofs, dc_form("Proof", dc_form("Obligation", dc_sym(on), dc_int(ob), NULL), dc_form("CnfSha256", sx_str(pdg), NULL), NULL));
            cnf_free(&cn);
        }
        if (pr != 1) { sx_free(proofs); proofs = NULL; }
        if (pr == 0) { sx_free(val); sx_free(ev); sx_free(claim); sx_free(subj); free(nd);
            return dc_unsupported(m, "CheckBlockPartition: decision diagrams and SAT solver disagree (%s)", why); }
        if (pr == 1) {
            sx_push(ev->items[1], dc_form("Proof", dc_form("Solver", dc_sym("cadical-3.0.1"), NULL), dc_form("Format", dc_sym("LRAT"), NULL),
                                          dc_form("Checker", dc_sym("cake_lpr-033aad5"), NULL), dc_form("SolverSha256", sx_str(sym_sol_sha), NULL), dc_form("CheckerSha256", sx_str(sym_chk_sha), NULL), proofs, dc_form("Generator", dc_sym("dcalc-symgen"), dc_sym(SYM_GEN_VERSION), NULL), NULL));
            res = dc_envelope_scoped(m, VERDICT_HOLDS, 1, claim, subj, val, ev, NULL, &sc);
        } else {
            char rs[256]; snprintf(rs, sizeof rs, "decision-diagram answer; obligations not yet replayed by a checked proof (%s)", why);
            res = dc_envelope_scoped(m, VERDICT_HOLDS, 1, claim, subj, val, ev, rs, &sc);
            sym_set_conditional(res, dg);
        }
    }
    free(nd);
    return res;
}

/* ---- part 4: MinimizeForQueries on a symbolic machine ----
 * Classes are the fibers of a list of tests (word, port, bit), each a BDD.  Tests start
 * from the observation bits; for every kept test t and action a the test t.a (apply a,
 * then t) is tried; a test is kept only when it splits a class.  When no t.a splits,
 * every t.a is constant on the classes, so the partition is stable (and coarsest:
 * every split is forced by a test).  The kept tests form the splitting tree. */
#define SYM_MAXCL 256
#define SYM_MAXT 64
#define SYM_MAXWD 8
/* CheckNow/CheckBehavioral enumerate the fibers of the encoding up to this width (2^12 fibers).  Wider
 * CheckNow encodings are answered only when each code bit is one state bit (a projection), by
 * quantifying the other state bits, up to SYM_NOW_PROJ_MAXW (fiber count kept in an int). */
#define SYM_NOW_ENUM_MAXW 12
#define SYM_NOW_PROJ_MAXW 30
typedef struct { int nw, word[SYM_MAXWD], port, bit; DcBdd f; } STest;

static int sym_split(DcBddMgr *bm, DcBdd *cl, int *ncl, DcBdd f) {   /* 1 split, 0 none, -1 overflow */
    int n0 = *ncl, did = 0;
    for (int i = 0; i < n0; i++) {
        DcBdd a = dc_bdd_and(bm, cl[i], f), b = dc_bdd_and(bm, cl[i], dc_bdd_not(bm, f));
        if (a && b) { if (*ncl == SYM_MAXCL) return -1; cl[i] = a; cl[(*ncl)++] = b; did = 1; }
    }
    return did;
}

/* Resumable refinement (Lemma 4.17): T[0..nt0) and cl[0..ncl0) are a stable partition for
 * the observation ports < p0 (ncl0 == 0: start from scratch).  Ports >= p0 are the added
 * queries; their bits split the old classes and the closure continues from there. */
static int sym_refine_from(DcBddMgr *bm, const SymMod *S, const SMach *M, const SymVal *av, SymVal *ob, const DcBdd *xv,
                           STest *T, int *ntp, DcBdd *cl, int *nclp, int p0, int nt0, int ncl0, char *err, size_t es) {
    int nt = nt0, ncl = ncl0, rc = 0;
    if (!ncl) { ncl = 1; cl[0] = 1; nt = 0; p0 = 0; }
    for (int p = 0; p < p0; p++) { int r = sym_apply(bm, S, M->obs[p].map, xv, &ob[p], err, es); if (r) return r == -2 ? -3 : -2; }
    for (int p = p0; p < M->nobs && !rc; p++) {
        { int r = sym_apply(bm, S, M->obs[p].map, xv, &ob[p], err, es); if (r) return r == -2 ? -3 : -2; }
        for (int k = 0; k < ob[p].w && !rc; k++) {
            int sp = sym_split(bm, cl, &ncl, ob[p].b[k]);
            if (sp < 0 || (sp && nt == SYM_MAXT)) rc = -1;
            else if (sp) T[nt++] = (STest){ 0, {0}, p, k, ob[p].b[k] };
        }
    }
    for (int i = 0; i < nt && !rc; i++)
        for (int a = 0; a < M->nact && !rc; a++) {
            DcBdd f = dc_bdd_compose(bm, T[i].f, av[a].b);
            int sp = sym_split(bm, cl, &ncl, f);
            if (sp < 0 || (sp && (nt == SYM_MAXT || T[i].nw == SYM_MAXWD))) { rc = -1; break; }
            if (!sp) continue;
            STest t = T[i]; t.f = f; t.word[0] = a; memcpy(t.word + 1, T[i].word, (size_t)T[i].nw * sizeof(int)); t.nw = T[i].nw + 1;
            T[nt++] = t;
        }
    *ntp = nt; *nclp = ncl; return rc;
}
static int sym_refine(DcBddMgr *bm, const SymMod *S, const SMach *M, const SymVal *av, SymVal *ob, const DcBdd *xv,
                      STest *T, int *ntp, DcBdd *cl, int *nclp, char *err, size_t es) {   /* 0 ok, -1 overflow, -2 invalid, -3 outside the symbolic fragment (Unsupported) */
    return sym_refine_from(bm, S, M, av, ob, xv, T, ntp, cl, nclp, 0, 0, 0, err, es);
}

/* Proof obligation for a symbolic refinement, on two copies x, y of the word:
 * same value on every kept test  =>  same observation bits and same value of t.a for
 * every test t and action a.  UNSAT means the test fibers form a congruence that refines
 * the observations (stability); distinct test vectors on the representatives (checked
 * concretely) show every class split is forced by a test (coarseness). */
static int cnf_test(Cnf *c, const SymMod *S, const SMach *M, int pre, const STest *t, const int *vec, int *lit) {
    int W = S->car[M->states].width, cur[SYM_MAXW]; CVal y;
    memcpy(cur, vec, (size_t)W * sizeof(int));
    if (pre >= 0) { if (cnf_map(c, S, M->act[pre].map, cur, &y)) return -1; memcpy(cur, y.b, (size_t)W * sizeof(int)); }
    for (int k = 0; k < t->nw; k++) { if (cnf_map(c, S, M->act[t->word[k]].map, cur, &y)) return -1; memcpy(cur, y.b, (size_t)W * sizeof(int)); }
    if (cnf_map(c, S, M->obs[t->port].map, cur, &y) || t->bit >= y.w) return -1;
    *lit = y.b[t->bit]; return 0;
}
static int sym_cnf_minimize(Cnf *c, const SymMod *S, const SMach *M, const STest *T, int nt, int *goal) {
    int W = S->car[M->states].width, xv[SYM_MAXW], yv[SYM_MAXW], lx, ly;
    if (cnf_init(c, 2 * W)) return -1;
    for (int i = 0; i < W; i++) { xv[i] = i + 1; yv[i] = W + i + 1; }
    int Tr = c->tru, same = Tr, viol = -Tr;
    for (int i = 0; i < nt; i++) {
        if (cnf_test(c, S, M, -1, &T[i], xv, &lx) || cnf_test(c, S, M, -1, &T[i], yv, &ly)) return -1;
        same = cnf_and(c, same, -cnf_xor(c, lx, ly));
    }
    for (int p = 0; p < M->nobs; p++) {
        CVal ox, oy; if (cnf_map(c, S, M->obs[p].map, xv, &ox) || cnf_map(c, S, M->obs[p].map, yv, &oy)) return -1;
        for (int k = 0; k < ox.w; k++) viol = cnf_or(c, viol, cnf_xor(c, ox.b[k], oy.b[k]));
    }
    for (int i = 0; i < nt; i++) for (int a = 0; a < M->nact; a++) {
        if (cnf_test(c, S, M, a, &T[i], xv, &lx) || cnf_test(c, S, M, a, &T[i], yv, &ly)) return -1;
        viol = cnf_or(c, viol, cnf_xor(c, lx, ly));
    }
    *goal = cnf_and(c, same, viol);
    return c->bad ? -1 : 0;
}
/* concrete: the representatives have pairwise distinct test vectors */
static int sym_reps_distinct(const SymMod *S, const SMach *M, const STest *T, int nt, const uint64_t *rep, int ncl) {
    static uint64_t vec[SYM_MAXCL];
    for (int i = 0; i < ncl; i++) {
        vec[i] = 0;
        for (int t = 0; t < nt; t++) {
            uint64_t x = rep[i], o;
            for (int k = 0; k < T[t].nw; k++) if (cmap(S, M->act[T[t].word[k]].map, x, &x)) return 0;
            if (cmap(S, M->obs[T[t].port].map, x, &o)) return 0;
            if ((o >> T[t].bit) & 1) vec[i] |= (uint64_t)1 << t;
        }
        for (int j = 0; j < i; j++) if (vec[j] == vec[i]) return 0;
    }
    return 1;
}

/* Splitting tree (Def 4.11) over the kept tests: each internal node is the first test that
 * splits its classes (values computed concretely on the representatives); leaves are the
 * classes with their concrete representatives. */
static int sym_test_vec(const SymMod *S, const SMach *M, const STest *T, int nt, const uint64_t *rep, int ncl, uint64_t *vec) {
    for (int i = 0; i < ncl; i++) {
        vec[i] = 0;
        for (int t = 0; t < nt; t++) {
            uint64_t x = rep[i], o;
            for (int k = 0; k < T[t].nw; k++) if (cmap(S, M->act[T[t].word[k]].map, x, &x)) return -1;
            if (cmap(S, M->obs[T[t].port].map, x, &o)) return -1;
            if ((o >> T[t].bit) & 1) vec[i] |= (uint64_t)1 << t;
        }
    }
    return 0;
}
static Sx *sym_tree(const SMach *M, const STest *T, int nt, const uint64_t *vec, const uint64_t *rep, const int *ids, int n, int *nodes, int *maxw) {
    char b[32];
    if (n == 1) { snprintf(b, sizeof b, "%llu", (unsigned long long)rep[ids[0]]); return dc_form("Leaf", dc_form("Rep", dc_sym(b), NULL), NULL); }
    for (int t = 0; t < nt; t++) {
        int z[SYM_MAXCL], o[SYM_MAXCL], nz = 0, no = 0;
        for (int k = 0; k < n; k++) { if ((vec[ids[k]] >> t) & 1) o[no++] = ids[k]; else z[nz++] = ids[k]; }
        if (!nz || !no) continue;
        Sx *l = sym_tree(M, T, nt, vec, rep, z, nz, nodes, maxw), *r = l ? sym_tree(M, T, nt, vec, rep, o, no, nodes, maxw) : NULL;
        if (!l || !r) { sx_free(l); return NULL; }
        Sx *w = dc_form("Word", NULL); for (int k = 0; k < T[t].nw; k++) sx_push(w, dc_sym(M->act[T[t].word[k]].name));
        if (T[t].nw > *maxw) *maxw = T[t].nw;
        snprintf(b, sizeof b, "%d", T[t].bit); (*nodes)++;
        return dc_form("Split", w, dc_form("Observe", dc_sym(M->obs[T[t].port].name), dc_sym(b), NULL),
                       dc_form("Zero", l, NULL), dc_form("One", r, NULL), NULL);
    }
    return NULL;   /* classes not separated by the tests */
}

/* ---- linear backend over F2 (spec 6.2: ParityQuotient) ----
 * A syntactic compiler turns Body terms into F2 matrices (row j = mask of the input bits
 * whose XOR is output bit j); any non-linear operator or constant offset rejects the map.
 * The observable space is the closure of the observation rows under r -> r.A_a; its
 * dimension k gives 2^k classes and W-k unobservable dimensions.  Stability is the matrix
 * identity B_j.A_a = sum_l K_a[j][l] B_l, replayed by multiplication. */
typedef struct { int w; uint64_t k; uint64_t row[SYM_MAXW]; unsigned char c[SYM_MAXW]; } LVal;
static void lwiden(LVal *v, int w) {
    if (v->w >= 0) return;
    uint64_t k = v->k; v->w = w;
    for (int i = 0; i < w; i++) { v->row[i] = 0; v->c[i] = (k >> i) & 1; }
}
static int lbool(LVal *v) { if (v->w < 0) { if (v->k > 1) return -1; lwiden(v, 1); } return v->w == 1 ? 0 : -1; }
static int lin_term(const Sx *t, const char *var, int W, LVal *o) {
    LVal a, b; uint64_t i, j;
    memset(o, 0, sizeof *o);
    if (t->kind == SX_SYM) {
        if (!strcmp(t->text, var)) { o->w = W; for (int q = 0; q < W; q++) o->row[q] = (uint64_t)1 << q; return 0; }
        if (lit_of(t, &o->k)) { o->w = -1; return 0; }
        return -1;
    }
    if (t->kind != SX_LIST || !t->n || t->items[0]->kind != SX_SYM) return -1;
    const char *h = t->items[0]->text; size_t n = t->n;
#define LT(k, v) if (lin_term(t->items[k], var, W, &v)) return -1
#define LX(k, v, lim) (lit_of(t->items[k], &v) && v < (uint64_t)(lim))
    if (!strcmp(h, "BitAt") && n == 3) { LT(1, a); if (a.w < 0 || !LX(2, i, a.w)) return -1; o->w = 1; o->row[0] = a.row[i]; o->c[0] = a.c[i]; return 0; }
    if (!strcmp(h, "Gather") && dc_eval_beyond_release() && n >= 3 && n - 2 <= SYM_MAXW) { LT(1, a); if (a.w < 0) return -1;
        for (size_t k = 2; k < n; k++) { if (!LX(k, i, a.w)) return -1; o->row[k - 2] = a.row[i]; o->c[k - 2] = a.c[i]; } o->w = (int)(n - 2); return 0; }
    if (!strcmp(h, "Slice") && n == 4) { LT(1, a); if (a.w < 0 || !LX(2, i, a.w) || !LX(3, j, a.w) || j < i) return -1;
        o->w = (int)(j - i + 1); for (uint64_t q = i; q <= j; q++) { o->row[q - i] = a.row[q]; o->c[q - i] = a.c[q]; } return 0; }
    if (!strcmp(h, "SwapBits") && n == 4) { LT(1, a); if (a.w < 0 || !LX(2, i, a.w) || !LX(3, j, a.w)) return -1;
        *o = a; o->row[i] = a.row[j]; o->row[j] = a.row[i]; o->c[i] = a.c[j]; o->c[j] = a.c[i]; return 0; }
    if (!strcmp(h, "RotateRange") && n == 4) { LT(1, a); if (a.w < 0 || !LX(2, i, a.w) || !LX(3, j, a.w) || j < i) return -1;
        *o = a; for (uint64_t q = i + 1; q <= j; q++) { o->row[q] = a.row[q - 1]; o->c[q] = a.c[q - 1]; } o->row[i] = a.row[j]; o->c[i] = a.c[j]; return 0; }
    if (!strcmp(h, "SetBit") && n == 4) { LT(1, a); LT(3, b); if (a.w < 0 || !LX(2, i, a.w) || lbool(&b)) return -1;
        *o = a; o->row[i] = b.row[0]; o->c[i] = b.c[0]; return 0; }
    if (!strcmp(h, "Parity") && n == 2) { LT(1, a); if (a.w < 0) return -1;
        o->w = 1; for (int q = 0; q < a.w; q++) { o->row[0] ^= a.row[q]; o->c[0] ^= a.c[q]; } return 0; }
    if (!strcmp(h, "Not") && n == 2) { LT(1, a); if (lbool(&a)) return -1; *o = a; o->c[0] ^= 1; return 0; }
    if (!strcmp(h, "Xor") && n == 3) { LT(1, a); LT(2, b); if (a.w < 0 && b.w < 0) return -1;
        lwiden(&a, b.w); lwiden(&b, a.w); if (a.w != b.w) return -1;
        o->w = a.w; for (int q = 0; q < a.w; q++) { o->row[q] = a.row[q] ^ b.row[q]; o->c[q] = a.c[q] ^ b.c[q]; } return 0; }
#undef LT
#undef LX
    return -1;   /* And, Or, Eq, IsZero, ...: not linear */
}
static int lin_map(const SymMod *S, int mi, LVal *o) {
    const SMap *mp = &S->map[mi];
    if (lin_term(mp->body, mp->var->text, S->car[mp->from].width, o)) return -1;
    lwiden(o, S->car[mp->to].width);
    if (o->w != S->car[mp->to].width) return -1;
    for (int q = 0; q < o->w; q++) if (o->c[q]) return -1;   /* affine offset: outside the linear backend */
    /* cross-check against the concrete evaluator */
    uint64_t x = 0x9E3779B97F4A7C15ULL ^ (uint64_t)mi;
    for (int t = 0; t < 128; t++) {
        uint64_t w = (t < 64 ? ((uint64_t)1 << (t % S->car[mp->from].width)) : (x ^= x << 13, x ^= x >> 7, x ^= x << 17)) & cmask(S->car[mp->from].width), y, z = 0;
        sym_res_xcheck++;
        if (cmap(S, mi, w, &y)) return -1;
        for (int q = 0; q < o->w; q++) if (__builtin_parityll(o->row[q] & w)) z |= (uint64_t)1 << q;
        if (y != z) return -1;
    }
    return 0;
}
static uint64_t lin_comp(uint64_t r, const LVal *f) { uint64_t x = 0; for (int j = 0; j < f->w; j++) if ((r >> j) & 1) x ^= f->row[j]; return x; }
typedef struct { uint64_t B[64], er[64], ec[64]; int piv[64], k; } LBasis;
static uint64_t lin_reduce(const LBasis *L, uint64_t v, uint64_t *comb) {
    *comb = 0;
    while (v) { int p = 63 - __builtin_clzll(v), e = L->piv[p]; if (e < 0) break; v ^= L->er[e]; *comb ^= L->ec[e]; }
    return v;
}
static void lin_add(LBasis *L, uint64_t v) {
    uint64_t c, r = lin_reduce(L, v, &c);
    if (!r || L->k == 64) return;
    int e = L->k; L->B[e] = v; L->er[e] = r; L->ec[e] = c ^ ((uint64_t)1 << e); L->piv[63 - __builtin_clzll(r)] = e; L->k++;
}
/* NULL when the machine is not linear; *ok = identities replayed and 2^k == ncl. */
static Sx *sym_linear(const SymMod *S, const SMach *M, int ncl, int *ok) {
    static LVal act[SYM_MAXP], obs[SYM_MAXP]; static LBasis L; int W = S->car[M->states].width; char hb[32];
    *ok = 0;
    for (int a = 0; a < M->nact; a++) if (lin_map(S, M->act[a].map, &act[a])) return NULL;
    for (int p = 0; p < M->nobs; p++) if (lin_map(S, M->obs[p].map, &obs[p])) return NULL;
    memset(&L, 0, sizeof L); for (int i = 0; i < 64; i++) L.piv[i] = -1;
    for (int p = 0; p < M->nobs; p++) for (int q = 0; q < obs[p].w; q++) lin_add(&L, obs[p].row[q]);
    for (int i = 0; i < L.k; i++) for (int a = 0; a < M->nact; a++) lin_add(&L, lin_comp(L.B[i], &act[a]));
    int rep = 1; Sx *basis = dc_form("Basis", NULL), *trans = dc_form("Transitions", NULL);
    for (int i = 0; i < L.k; i++) { snprintf(hb, sizeof hb, "%llx", (unsigned long long)L.B[i]); sx_push(basis, dc_form("Row", sx_str(hb), NULL)); }
    for (int a = 0; a < M->nact; a++) {
        Sx *K = dc_form("K", NULL);
        for (int j = 0; j < L.k; j++) {
            uint64_t v = lin_comp(L.B[j], &act[a]), c, x = 0;
            if (lin_reduce(&L, v, &c)) rep = 0;
            for (int l = 0; l < L.k; l++) if ((c >> l) & 1) x ^= L.B[l];   /* replay by multiplication */
            if (x != v) rep = 0;
            snprintf(hb, sizeof hb, "%llx", (unsigned long long)c); sx_push(K, sx_str(hb));
        }
        sx_push(trans, dc_form("Action", dc_sym(M->act[a].name), K, NULL));
    }
    if (L.k > 30 || ((long)1 << L.k) != ncl) rep = 0;
    *ok = rep;
    return dc_form("Linear", dc_form("Field", dc_sym("F2"), NULL), dc_form("ObservableDimension", dc_int(L.k), NULL),
                   dc_form("UnobservableDimension", dc_int(W - L.k), NULL), basis, trans,
                   dc_form("Replayed", dc_sym(rep ? "True" : "False"), NULL), NULL);
}

/* ---- syntactic cone-of-influence pass ----
 * Each Body term is read as per-output-bit masks of the input bits it mentions (no
 * evaluation).  The cone is the least set containing the bits read by the observations
 * and closed under: bit j kept and action a  =>  every bit that a's output bit j reads. */
typedef struct { int w; uint64_t m[SYM_MAXW]; } MVal;
static int sup_term(const Sx *t, const char *var, int W, MVal *o) {
    MVal a, b; uint64_t i, j, k;
    memset(o, 0, sizeof *o);
    if (t->kind == SX_SYM) {
        if (!strcmp(t->text, var)) { o->w = W; for (int q = 0; q < W; q++) o->m[q] = (uint64_t)1 << q; return 0; }
        if (lit_of(t, &k)) { o->w = -1; return 0; }
        return -1;
    }
    if (t->kind != SX_LIST || !t->n || t->items[0]->kind != SX_SYM) return -1;
    const char *h = t->items[0]->text; size_t n = t->n;
#define ST(q, v) if (sup_term(t->items[q], var, W, &v)) return -1
#define SX_(q, v, lim) (lit_of(t->items[q], &v) && v < (uint64_t)(lim))
    if (!strcmp(h, "BitAt") && n == 3) { ST(1, a); if (a.w < 0 || !SX_(2, i, a.w)) return -1; o->w = 1; o->m[0] = a.m[i]; return 0; }
    if (!strcmp(h, "Gather") && dc_eval_beyond_release() && n >= 3 && n - 2 <= SYM_MAXW) { ST(1, a); if (a.w < 0) return -1;
        for (size_t k = 2; k < n; k++) { if (!SX_(k, i, a.w)) return -1; o->m[k - 2] = a.m[i]; } o->w = (int)(n - 2); return 0; }
    if (!strcmp(h, "Slice") && n == 4) { ST(1, a); if (a.w < 0 || !SX_(2, i, a.w) || !SX_(3, j, a.w) || j < i) return -1;
        o->w = (int)(j - i + 1); for (uint64_t q = i; q <= j; q++) o->m[q - i] = a.m[q]; return 0; }
    if (!strcmp(h, "SwapBits") && n == 4) { ST(1, a); if (a.w < 0 || !SX_(2, i, a.w) || !SX_(3, j, a.w)) return -1;
        *o = a; o->m[i] = a.m[j]; o->m[j] = a.m[i]; return 0; }
    if (!strcmp(h, "RotateRange") && n == 4) { ST(1, a); if (a.w < 0 || !SX_(2, i, a.w) || !SX_(3, j, a.w) || j < i) return -1;
        *o = a; for (uint64_t q = i + 1; q <= j; q++) o->m[q] = a.m[q - 1]; o->m[i] = a.m[j]; return 0; }
    if (!strcmp(h, "SetBit") && n == 4) { ST(1, a); ST(3, b); if (a.w < 0 || !SX_(2, i, a.w)) return -1;
        *o = a; o->m[i] = b.w < 0 ? 0 : b.m[0]; return 0; }
    if ((!strcmp(h, "Parity") || !strcmp(h, "IsZero") || !strcmp(h, "Not")) && n == 2) { ST(1, a);
        o->w = 1; for (int q = 0; q < a.w; q++) o->m[0] |= a.m[q]; return 0; }
    if ((!strcmp(h, "And") || !strcmp(h, "Or") || !strcmp(h, "Xor")) && n == 3) { ST(1, a); ST(2, b);
        int w = a.w >= 0 ? a.w : b.w; if (w < 0) { o->w = -1; return 0; }
        o->w = w; for (int q = 0; q < w; q++) o->m[q] = (a.w >= 0 ? a.m[q] : 0) | (b.w >= 0 ? b.m[q] : 0); return 0; }
    if (!strcmp(h, "Eq") && n == 3) { ST(1, a); ST(2, b);
        o->w = 1; for (int q = 0; q < a.w; q++) o->m[0] |= a.m[q]; for (int q = 0; q < b.w; q++) o->m[0] |= b.m[q]; return 0; }
    if (sym_nat && nat_symhead(h) && n == 3) {   /* NatArith (doc03 s3.13): conservative cone, every output bit reads every input bit of both operands */
        ST(1, a); ST(2, b);
        int w = (h[0] == 'L') ? 1 : (a.w >= 0 ? a.w : b.w); if (w < 0) { o->w = -1; return 0; }
        uint64_t all = 0; for (int q = 0; q < a.w; q++) all |= a.m[q]; for (int q = 0; q < b.w; q++) all |= b.m[q];
        o->w = w; for (int q = 0; q < w; q++) o->m[q] = all; return 0; }
#undef ST
#undef SX_
    return -1;
}
static int sup_map(const SymMod *S, int mi, MVal *o) {
    const SMap *mp = &S->map[mi];
    if (sup_term(mp->body, mp->var->text, S->car[mp->from].width, o)) return -1;
    if (o->w < 0) { o->w = S->car[mp->to].width; for (int q = 0; q < o->w; q++) o->m[q] = 0; }
    return o->w == S->car[mp->to].width ? 0 : -1;
}
static Sx *sym_cone(const SymMod *S, const SMach *M) {
    static MVal act[SYM_MAXP]; MVal ob; uint64_t cone = 0, prev; int W = S->car[M->states].width;
    for (int p = 0; p < M->nobs; p++) { if (sup_map(S, M->obs[p].map, &ob)) return NULL; for (int q = 0; q < ob.w; q++) cone |= ob.m[q]; }
    for (int a = 0; a < M->nact; a++) if (sup_map(S, M->act[a].map, &act[a])) return NULL;
    do { prev = cone;
        for (int a = 0; a < M->nact; a++) for (int j = 0; j < W; j++) if ((cone >> j) & 1) cone |= act[a].m[j];
    } while (cone != prev);
    Sx *bits = dc_form("Dropped", NULL); int kept = 0;
    for (int j = 0; j < W; j++) { if ((cone >> j) & 1) kept++; else sx_push(bits, dc_int(j)); }
    return dc_form("Cone", dc_form("Pass", dc_sym("Syntactic"), NULL), dc_form("Kept", dc_int(kept), NULL), dc_form("Width", dc_int(W), NULL), bits, NULL);
}

static Sx *sym_req_cone(DcRun *r, const SymMod *S, const Sx *q, int slot, int mi, const char *why);
static Sx *sym_req_minimize(DcRun *r, const SymMod *S, const Sx *q, int slot) {
    DcModule *m = r->m; const char *h = "MinimizeForQueries", *mn; char err[256];
    if (sname(q, 1, &mn)) return dc_invalid(m, "%s: field machine missing or not a name", h);
    if (q->n > 2) return dc_unsupported(m, "%s: Under/Budget fields are outside the M3 symbolic engine", h);
    int mi = sfind_mach(S, mn);
    if (mi < 0) return dc_invalid(m, "%s: %s names no machine", h, mn);
    const SMach *M = &S->mach[mi];
    if (S->car[M->states].reach && !dc_eval_beyond_release()) return dc_unsupported(m, "%s: a machine on a reach carrier is outside this step of M3", h);   /* release 1 unchanged (decision 2) */
    if (S->car[M->states].reach) return sym_req_cone(r, S, q, slot, mi, "a machine on a reach carrier is outside the partition engine; ");   /* T-SYM, beyond release */
    SymEnv E; if (senv_init(&E, S->car[M->states].width)) return dc_unsupported(m, "%s: out of memory", h);
    DcBddMgr *bm = E.bm; SymVal av[SYM_MAXP], ob[SYM_MAXP];
    static STest T[SYM_MAXT]; DcBdd cl[SYM_MAXCL]; int nt = 0, ncl = 1, rc = 0; cl[0] = 1;
    { int r = mach_acts(&E, S, M, av, err, sizeof err); if (r) { dc_bdd_free(bm); return r == -2 ? dc_unsupported(m, "%s: %s", h, err) : dc_invalid(m, "%s: %s", h, err); } }
    rc = sym_refine(bm, S, M, av, ob, E.xv, T, &nt, cl, &ncl, err, sizeof err);
    if (rc == -2) { dc_bdd_free(bm); return dc_invalid(m, "%s: %s", h, err); }
    if (rc == -3) { dc_bdd_free(bm); return dc_unsupported(m, "%s: %s", h, err); }   /* outside the symbolic fragment */
    if ((rc || dc_bdd_failed(bm)) && !dc_eval_beyond_release()) { dc_bdd_free(bm); return dc_unsupported(m, "%s: more than %d classes, %d tests or BDD limit", h, SYM_MAXCL, SYM_MAXT); }   /* release 1 unchanged */
    if (rc || dc_bdd_failed(bm)) { dc_bdd_free(bm);   /* T-SYM, beyond release: past the partition engine, the observation cone */
        char wy[160]; snprintf(wy, sizeof wy, "more than %d classes, %d tests or BDD limit in the partition engine; ", SYM_MAXCL, SYM_MAXT);
        return sym_req_cone(r, S, q, slot, mi, wy); }
    /* independent self-check: observation bits constant and every action maps a class into one class */
    int ok = 1; uint64_t rep[SYM_MAXCL]; double sz[SYM_MAXCL];
    for (int i = 0; i < ncl; i++) { dc_bdd_min_word(bm, cl[i], &rep[i]); sz[i] = dc_bdd_satcount(bm, cl[i]); }
    for (int i = 0; i < ncl && ok; i++) {
        for (int p = 0; p < M->nobs && ok; p++) for (int k = 0; k < ob[p].w; k++) {
            DcBdd t = dc_bdd_eval(bm, ob[p].b[k], rep[i]) ? dc_bdd_not(bm, ob[p].b[k]) : ob[p].b[k];
            if (dc_bdd_and(bm, cl[i], t)) { ok = 0; break; }
        }
        for (int a = 0; a < M->nact && ok; a++) {
            uint64_t y = sv_eval(&E, &av[a], rep[i]); int d = -1;
            for (int j = 0; j < ncl; j++) if (dc_bdd_eval(bm, cl[j], y)) d = j;
            if (d < 0 || dc_bdd_and(bm, cl[i], dc_bdd_not(bm, dc_bdd_compose(bm, cl[d], av[a].b)))) ok = 0;
        }
    }
    double tot = 0; for (int i = 0; i < ncl; i++) tot += sz[i];
    if (tot != dc_bdd_satcount(bm, 1)) ok = 0;
    size_t nodes = dc_bdd_nodes(bm); dc_bdd_free(bm);
    sym_res_words = ncl; sym_res_nodes = nodes;
    /* blocks in order of their least word */
    int ord[SYM_MAXCL]; for (int i = 0; i < ncl; i++) ord[i] = i;
    for (int i = 1; i < ncl; i++) for (int j = i; j > 0 && rep[ord[j]] < rep[ord[j - 1]]; j--) { int t = ord[j]; ord[j] = ord[j - 1]; ord[j - 1] = t; }
    Sx *part = dc_form("Partition", NULL); char nb[48], dgin[8192]; size_t dl = (size_t)snprintf(dgin, sizeof dgin, "%s|%s|MinimizeForQueries|", m->digest, mn);
    for (int k = 0; k < ncl; k++) {
        int i = ord[k]; char rb[32]; snprintf(rb, sizeof rb, "%llu", (unsigned long long)rep[i]); snprintf(nb, sizeof nb, "%.0f", sz[i]);
        sx_push(part, dc_form("Block", dc_form("Rep", dc_sym(rb), NULL), dc_form("Size", dc_sym(nb), NULL), NULL));
    }
    Sx *tests = dc_form("Tests", NULL);
    for (int i = 0; i < nt; i++) {
        Sx *w = dc_form("Word", NULL); for (int k = 0; k < T[i].nw; k++) sx_push(w, dc_sym(M->act[T[i].word[k]].name));
        snprintf(nb, sizeof nb, "%d", T[i].bit);
        sx_push(tests, dc_form("Test", w, dc_form("Observe", dc_sym(M->obs[T[i].port].name), dc_sym(nb), NULL), NULL));
        char *ts = sx_print(tests->items[tests->n - 1]); dl += (size_t)snprintf(dgin + dl, dl < sizeof dgin ? sizeof dgin - dl : 0, "%s;", ts); free(ts);
        if (dl >= sizeof dgin) dl = sizeof dgin - 1;
    }
    char dg[65]; dc_sha256_hex(dgin, dl, dg);
    snprintf(nb, sizeof nb, "%d", ncl);
    Sx *val = dc_form("Value", dc_form("Refinement", dc_form("Representation", dc_sym(slot >= 0 ? m->der[slot].name : "?"), NULL), part,
                                       dc_form("Classes", dc_sym(nb), NULL), NULL), NULL);
    snprintf(nb, sizeof nb, "%zu", nodes);
    Sx *ev = dc_form("Evidence", dc_form("Certificate", dc_form("Kind", dc_sym("SplittingTree"), NULL), tests,
                     dc_form("ObligationDigest", sx_str(dg), NULL), dc_form("BddNodes", dc_sym(nb), NULL), NULL), NULL);
    DcScope sc = { "M3-SymbolicBitVector", -1, "", NULL };
    Sx *subj = dc_form("Subject", dc_form("Machine", dc_sym(mn), NULL), NULL);
    {   /* splitting tree with concrete representatives */
        static uint64_t vec[SYM_MAXCL]; int nodes_t = 0, maxw = 0; Sx *tree = NULL;
        if (nt <= 63 && !sym_test_vec(S, M, T, nt, rep, ncl, vec)) tree = sym_tree(M, T, nt, vec, rep, ord, ncl, &nodes_t, &maxw);
        if (!tree) ok = 0;
        else {
            Sx *reps = dc_form("Representatives", NULL);
            for (int k = 0; k < ncl; k++) { char rb[32]; snprintf(rb, sizeof rb, "%llu", (unsigned long long)rep[ord[k]]); sx_push(reps, dc_sym(rb)); }
            sx_push(ev->items[1], dc_form("Tree", dc_form("Nodes", dc_int(nodes_t), NULL), dc_form("MaxWord", dc_int(maxw), NULL), tree, NULL));
            sx_push(ev->items[1], reps);
            Sx *cone = sym_cone(S, M); if (cone) sx_push(ev->items[1], cone);
            int lok; Sx *lin = sym_linear(S, M, ncl, &lok);
            if (lin) { sx_push(ev->items[1], lin); if (!lok) ok = 0; }
        }
    }
    if (ok && (nt > 63 || !sym_reps_distinct(S, M, T, nt, rep, ncl))) ok = 0;
    if (!ok) return dc_envelope_scoped(m, VERDICT_HOLDS, 0, dc_claim_of(q, "Literal"), subj, val, ev, "self-check of the refinement failed", &sc);
    Cnf cn; int goal, pr = -1; char pdg[65] = "", why[160] = "proof not attempted";
    memset(&cn, 0, sizeof cn);
    if (sym_cnf_minimize(&cn, S, M, T, nt, &goal) == 0) pr = sym_prove(&cn, goal, pdg, why, sizeof why);
    else snprintf(why, sizeof why, "CNF generation failed");
    cnf_free(&cn);
    if (pr == 0) { sx_free(val); sx_free(ev); sx_free(subj);
        return dc_unsupported(m, "%s: decision diagrams and SAT solver disagree (%s)", h, why); }
    Sx *res;
    if (pr == 1) {
        sx_push(ev->items[1], dc_form("Proof", dc_form("Solver", dc_sym("cadical-3.0.1"), NULL), dc_form("Format", dc_sym("LRAT"), NULL),
                                      dc_form("Checker", dc_sym("cake_lpr-033aad5"), NULL), dc_form("SolverSha256", sx_str(sym_sol_sha), NULL), dc_form("CheckerSha256", sx_str(sym_chk_sha), NULL), dc_form("CnfSha256", sx_str(pdg), NULL), dc_form("Generator", dc_sym("dcalc-symgen"), dc_sym(SYM_GEN_VERSION), NULL), NULL));
        res = dc_envelope_scoped(m, VERDICT_HOLDS, 1, dc_claim_of(q, "Literal"), subj, val, ev, NULL, &sc);
    } else {
        char rs[256]; snprintf(rs, sizeof rs, "decision-diagram answer; obligations not yet replayed by a checked proof (%s)", why);
        res = dc_envelope_scoped(m, VERDICT_HOLDS, 1, dc_claim_of(q, "Literal"), subj, val, ev, rs, &sc);
        sym_set_conditional(res, dg);
    }
    return res;
}

/* CheckNow obligation on two copies: same code and some observation bit differs (UNSAT = holds). */
static int sym_cnf_now(Cnf *c, const SymMod *S, const SMach *M, int ei, int *goal) {
    int W = S->car[M->states].width, xv[SYM_MAXW], yv[SYM_MAXW];
    if (cnf_init(c, 2 * W)) return -1;
    for (int i = 0; i < W; i++) { xv[i] = i + 1; yv[i] = W + i + 1; }
    int Tr = c->tru, same = Tr, viol = -Tr; CVal ex, ey;
    if (cnf_map(c, S, ei, xv, &ex) || cnf_map(c, S, ei, yv, &ey)) return -1;
    for (int k = 0; k < ex.w; k++) same = cnf_and(c, same, -cnf_xor(c, ex.b[k], ey.b[k]));
    for (int p = 0; p < M->nobs; p++) {
        CVal ox, oy; if (cnf_map(c, S, M->obs[p].map, xv, &ox) || cnf_map(c, S, M->obs[p].map, yv, &oy)) return -1;
        for (int k = 0; k < ox.w; k++) viol = cnf_or(c, viol, cnf_xor(c, ox.b[k], oy.b[k]));
    }
    *goal = cnf_and(c, same, viol);
    return c->bad ? -1 : 0;
}

/* ---- part 5: CheckNow / CheckBehavioral of a Representation on a symbolic machine ----
 * The encoding is enumerated by its fibers (encode width <= 12).  CheckNow: every
 * observation is constant on each fiber.  CheckBehavioral: each fiber lies inside one
 * class of the behavioral partition (sym_refine); a failure gives a pair of words with
 * the same code and a separating word, replayed on the concrete evaluator. */
static int crun(const SymMod *S, const SMach *M, uint64_t x, const int *word, int nw, int port, uint64_t *o) {
    for (int k = 0; k < nw; k++) if (cmap(S, M->act[word[k]].map, x, &x)) return -1;
    return cmap(S, M->obs[port].map, x, o);
}
static int sym_replay_pair(const SymMod *S, const SMach *M, int ei, uint64_t x, uint64_t y, const int *word, int nw, int port) {
    uint64_t ex, ey, ox, oy;
    if (x == y || cmap(S, ei, x, &ex) || cmap(S, ei, y, &ey) || ex != ey) return 0;
    if (crun(S, M, x, word, nw, port, &ox) || crun(S, M, y, word, nw, port, &oy)) return 0;
    return ox != oy;
}
static Sx *sym_req_proj(DcRun *r, const SymMod *S, const Sx *q, const char *h, int slot, const char *why_wide);
static Sx *sym_req_repr(DcRun *r, const SymMod *S, const Sx *q, const char *h) {
    DcModule *m = r->m; const char *rn, *mn, *en; char err[256]; int mi, ei, meas = !strcmp(h, "MeasureBehavioral"), beh = meas || !strcmp(h, "CheckBehavioral");
    if (sname(q, 1, &rn)) return dc_invalid(m, "%s: field representation missing or not a name", h);
    if (q->n > 2) return dc_unsupported(m, "%s: extra fields are outside the M3 symbolic engine", h);
    const Sx *rd = sfind_decl(S, rn);
    if (!rd || !sx_head_is(rd, "Representation")) return dc_invalid(m, "%s: %s names no Representation", h, rn);
    if (sname(sfield(rd, "Of"), 1, &mn) || (mi = sfind_mach(S, mn)) < 0) return dc_invalid(m, "Representation %s: (Of Machine) names no machine", rn);
    if (sname(sfield(rd, "Encode"), 1, &en) || (ei = sfind_map(S, en)) < 0) return dc_invalid(m, "Representation %s: (Encode map) names no map", rn);
    for (size_t k = 2; k < rd->n; k++)
        if (!sx_head_is(rd->items[k], "Of") && !sx_head_is(rd->items[k], "Encode"))
            return dc_unsupported(m, "Representation %s: fields other than Of/Encode are outside the M3 symbolic engine", rn);
    const SMach *M = &S->mach[mi];
    if (S->car[M->states].reach) return dc_unsupported(m, "%s: a machine on a reach carrier is outside this step of M3", h);
    if (S->car[S->map[ei].from].width != S->car[M->states].width) return dc_invalid(m, "Representation %s: encode map is not on the machine states", rn);
    int ew = S->car[S->map[ei].to].width;
    if (ew > 12 && !dc_eval_beyond_release()) return dc_unsupported(m, "%s: an encoding wider than 12 bits is outside this step of M3", h);   /* release 1 unchanged (decision 2) */
    int wide = ew > SYM_NOW_ENUM_MAXW;   /* fibers enumerated up to this width; wider: projection encodings only (CheckNow) */
    if (wide && beh) return sym_req_proj(r, S, q, h, -1, "an encoding wider than 12 bits is outside the partition engine (SYM_NOW_ENUM_MAXW); ");   /* T-SYM: refutation only */
    if (wide && ew > SYM_NOW_PROJ_MAXW) return dc_unsupported(m, "%s: a projection encoding wider than %d bits is outside this step of M3 (SYM_NOW_PROJ_MAXW)", h, SYM_NOW_PROJ_MAXW);
    SymEnv E; if (senv_init(&E, S->car[M->states].width)) return dc_unsupported(m, "%s: out of memory", h);
    DcBddMgr *bm = E.bm; SymVal enc, av[SYM_MAXP], ob[SYM_MAXP]; static STest T[SYM_MAXT]; DcBdd cl[SYM_MAXCL]; int nt = 0, ncl = 1, rc = 0;
    { int r = sym_apply(bm, S, ei, E.xv, &enc, err, sizeof err); if (!r) r = mach_acts(&E, S, M, av, err, sizeof err);
      if (r) { dc_bdd_free(bm); return r == -2 ? dc_unsupported(m, "%s: %s", h, err) : dc_invalid(m, "%s: %s", h, err); } }
    if (beh) rc = sym_refine(bm, S, M, av, ob, E.xv, T, &nt, cl, &ncl, err, sizeof err);
    else for (int p = 0; p < M->nobs && !rc; p++) { int r = sym_apply(bm, S, M->obs[p].map, E.xv, &ob[p], err, sizeof err); if (r) rc = r == -2 ? -3 : -2; }
    if (rc == -2) { dc_bdd_free(bm); return dc_invalid(m, "%s: %s", h, err); }
    if (rc == -3) { dc_bdd_free(bm); return dc_unsupported(m, "%s: %s", h, err); }   /* outside the symbolic fragment */
    if (rc || dc_bdd_failed(bm)) { dc_bdd_free(bm); if (beh && dc_eval_beyond_release()) return sym_req_proj(r, S, q, h, -1, "class, test or BDD limit reached in the partition; ");   /* T-SYM */
        return dc_unsupported(m, "%s: class, test or BDD limit reached", h); }
    int found = 0, port = 0, word[SYM_MAXWD], nw = 0, nfib = 0; uint64_t x = 0, y = 0;
    for (uint64_t c = 0; !wide && c < ((uint64_t)1 << ew) && !found; c++) {
        DcBdd F = 1; uint64_t rep, w;
        for (int k = 0; k < ew; k++) F = dc_bdd_and(bm, F, ((c >> k) & 1) ? enc.b[k] : dc_bdd_not(bm, enc.b[k]));
        if (!dc_bdd_min_word(bm, F, &rep)) continue;
        nfib++;
        if (!beh) {
            for (int p = 0; p < M->nobs && !found; p++) for (int k = 0; k < ob[p].w; k++) {
                DcBdd d = dc_bdd_eval(bm, ob[p].b[k], rep) ? dc_bdd_not(bm, ob[p].b[k]) : ob[p].b[k];
                if (dc_bdd_min_word(bm, dc_bdd_and(bm, F, d), &w)) { found = 1; x = rep; y = w; port = p; nw = 0; break; }
            }
        } else {
            int i = -1; for (int j = 0; j < ncl; j++) if (dc_bdd_eval(bm, cl[j], rep)) i = j;
            if (i < 0) { found = -1; break; }
            if (dc_bdd_min_word(bm, dc_bdd_and(bm, F, dc_bdd_not(bm, cl[i])), &w)) {
                found = -1;
                for (int t = 0; t < nt; t++) if (dc_bdd_eval(bm, T[t].f, rep) != dc_bdd_eval(bm, T[t].f, w)) {
                    found = 1; x = rep; y = w; port = T[t].port; nw = T[t].nw; memcpy(word, T[t].word, (size_t)nw * sizeof(int)); break;
                }
            }
        }
    }
    if (wide) {   /* CheckNow, projection encoding: every code bit is one state bit (Gather, Slice) */
        int pv[SYM_MAXW], W = S->car[M->states].width; unsigned char used[SYM_MAXW] = {0};
        for (int k = 0; k < ew; k++) {
            pv[k] = -1; for (int v = 0; v < W; v++) if (enc.b[k] == E.xv[v]) pv[k] = v;
            if (pv[k] < 0 || used[pv[k]]) { dc_bdd_free(bm); return dc_unsupported(m, "%s: an encoding wider than 12 bits that is not a projection of distinct state bits is outside this step of M3", h); }
            used[pv[k]] = 1;
        }
        /* N(code) = some observation bit takes both values on the fiber: (exists free. o) and (exists free. not o) */
        DcBdd N = 0;
        for (int p = 0; p < M->nobs; p++) for (int k = 0; k < ob[p].w; k++) {
            DcBdd e1 = ob[p].b[k], e0 = dc_bdd_not(bm, ob[p].b[k]);
            for (int v = 0; v < W; v++) if (!used[v]) { e1 = dc_bdd_exists(bm, e1, v); e0 = dc_bdd_exists(bm, e0, v); }
            N = dc_bdd_or(bm, N, dc_bdd_and(bm, e1, e0));
        }
        if (N == 0) nfib = 1 << ew;   /* every fiber of a projection is non-empty and constant */
        else {   /* least code c in N (bit ew-1 most significant), then the enumeration path's choice on fiber c */
            uint64_t c = 0, rep, w; DcBdd G = N, F = 1;
            for (int k = ew - 1; k >= 0; k--) { DcBdd g0 = dc_bdd_restrict(bm, G, pv[k], 0); if (g0 != 0) G = g0; else { G = dc_bdd_restrict(bm, G, pv[k], 1); c |= (uint64_t)1 << k; } }
            for (int k = 0; k < ew; k++) F = dc_bdd_and(bm, F, ((c >> k) & 1) ? enc.b[k] : dc_bdd_not(bm, enc.b[k]));
            nfib = (int)c + 1;
            if (dc_bdd_min_word(bm, F, &rep))
                for (int p = 0; p < M->nobs && !found; p++) for (int k = 0; k < ob[p].w; k++) {
                    DcBdd d = dc_bdd_eval(bm, ob[p].b[k], rep) ? dc_bdd_not(bm, ob[p].b[k]) : ob[p].b[k];
                    if (dc_bdd_min_word(bm, dc_bdd_and(bm, F, d), &w)) { found = 1; x = rep; y = w; port = p; nw = 0; break; }
                }
            if (!found && !dc_bdd_failed(bm)) { dc_bdd_free(bm); return dc_unsupported(m, "%s: internal check failed (no separating observation on the least non-constant fiber)", h); }
        }
    }
    int failed = dc_bdd_failed(bm); size_t nodes = dc_bdd_nodes(bm); dc_bdd_free(bm);
    sym_res_words = nfib + (found > 0 ? 2 : 0); sym_res_nodes = nodes;
    if (failed) return dc_unsupported(m, "%s: BDD node limit reached", h);
    if (found < 0) return dc_unsupported(m, "%s: internal check failed (tests do not separate the witness pair)", h);
    DcScope sc = { "M3-SymbolicBitVector", -1, "", NULL };
    Sx *claim = dc_form("Claim", sx_copy(q), NULL);
    Sx *subj = dc_form("Subject", dc_form("Representation", dc_sym(rn), NULL), dc_form("Machine", dc_sym(mn), NULL), NULL);
    char xb[32], yb[32], nb[32];
    if (found) {
        snprintf(xb, sizeof xb, "%llu", (unsigned long long)x); snprintf(yb, sizeof yb, "%llu", (unsigned long long)y);
        Sx *wd = dc_form("Word", NULL); for (int k = 0; k < nw; k++) sx_push(wd, dc_sym(M->act[word[k]].name));
        Sx *wit = dc_form("Witness", dc_form("Pair", dc_sym(xb), dc_sym(yb), NULL), wd, dc_form("Observe", dc_sym(M->obs[port].name), NULL), NULL);
        int ok = sym_replay_pair(S, M, ei, x, y, word, nw, port);
        /* MeasureBehavioral, crisp observations, discount 1: a replayed separating pair with equal
         * codes gives defect >= 1, and 1 is the top of the crisp scale, so the interval is [1,1]. */
        Sx *val = meas ? dc_form("Value", dc_form("DefectMeasurement", dc_form("Defect", dc_form("Interval", dc_int(1), dc_int(1), NULL), NULL),
                                                  dc_form("Kind", dc_sym("Behavioral"), NULL), dc_form("Equality", dc_sym("Exact"), NULL), sx_copy(wit), NULL), NULL)
                       : dc_form("Value", dc_form("Refuted", sx_copy(wit), NULL), NULL);
        return dc_envelope_scoped(m, meas ? VERDICT_HOLDS : VERDICT_FAILS, ok, claim, subj, val, dc_form("Evidence", wit, NULL),
                                  ok ? NULL : "witness did not replay on the concrete evaluator", &sc);
    }
    char buf[512], dg[65]; int bl = snprintf(buf, sizeof buf, "%s|%s|%s|%s|%s", m->digest, h, rn, mn, en);
    dc_sha256_hex(buf, (size_t)bl, dg); snprintf(nb, sizeof nb, "%zu", nodes);
    Sx *val = meas ? dc_form("Value", dc_form("DefectMeasurement", dc_form("Defect", dc_form("Interval", dc_int(0), dc_int(0), NULL), NULL),
                                              dc_form("Kind", dc_sym("Behavioral"), NULL), dc_form("Equality", dc_sym("Exact"), NULL), NULL), NULL)
                   : dc_form("Value", dc_form("Holds", dc_form("Fibers", dc_int(nfib), NULL), NULL), NULL);
    Sx *ev = dc_form("Evidence", dc_form("Certificate", dc_form("Kind", dc_sym(beh ? "SymbolicBehavioralCandidate" : "SymbolicFiberCandidate"), NULL),
                     dc_form("ObligationDigest", sx_str(dg), NULL), dc_form("BddNodes", dc_sym(nb), NULL), NULL), NULL);
    Cnf cn; int goal, pr = -1; char pdg[65] = "", why[160] = "proof not attempted";
    memset(&cn, 0, sizeof cn);
    if (!beh) { if (sym_cnf_now(&cn, S, M, ei, &goal) == 0) pr = sym_prove(&cn, goal, pdg, why, sizeof why); else snprintf(why, sizeof why, "CNF generation failed"); }
    else snprintf(why, sizeof why, "behavioral proof obligations not generated in this step");
    cnf_free(&cn);
    if (pr == 0) { sx_free(val); sx_free(ev); sx_free(claim); sx_free(subj);
        return dc_unsupported(m, "%s: decision diagrams and SAT solver disagree (%s)", h, why); }
    Sx *res;
    if (pr == 1) {
        sx_push(ev->items[1], dc_form("Proof", dc_form("Solver", dc_sym("cadical-3.0.1"), NULL), dc_form("Format", dc_sym("LRAT"), NULL),
                                      dc_form("Checker", dc_sym("cake_lpr-033aad5"), NULL), dc_form("SolverSha256", sx_str(sym_sol_sha), NULL), dc_form("CheckerSha256", sx_str(sym_chk_sha), NULL), dc_form("CnfSha256", sx_str(pdg), NULL), dc_form("Generator", dc_sym("dcalc-symgen"), dc_sym(SYM_GEN_VERSION), NULL), NULL));
        res = dc_envelope_scoped(m, VERDICT_HOLDS, 1, claim, subj, val, ev, NULL, &sc);
    } else {
        char rs[256]; snprintf(rs, sizeof rs, "decision-diagram answer; obligations not yet replayed by a checked proof (%s)", why);
        res = dc_envelope_scoped(m, VERDICT_HOLDS, 1, claim, subj, val, ev, rs, &sc);
        sym_set_conditional(res, dg);
    }
    return res;
}

/* M7 opt-in (Use Discovery, F07): (ClockRates M (Under mu) (Library Coordinates) (Kind Mean)).  Exact mean clock
 * rate r_i = mu{x : class(x) != class(x xor e_i)} per coordinate under a declared Uniform law, classes = the coarsest
 * stable refinement (as MinimizeForQueries).  The hypotheses (product law with full support, coordinate library)
 * are checked from the declarations and recorded in the certificate; other laws, libraries or kinds are Unsupported. */
static int sym_uniform_measure(const Sx *src, const char *mu) {
    for (size_t i = 2; src && i < src->n; i++) { const Sx *d = src->items[i];
        if (sx_head_is(d, "Measure") && d->n >= 3 && sx_is_sym(d->items[1], mu))
            for (size_t k = 2; k < d->n; k++) if (sx_head_is(d->items[k], "Uniform") && d->items[k]->n == 1) return 1; }
    return 0;
}
/* M7 gate 6: a (Masses ...) measure on a (BitVector k) carrier that lists fewer than 2^k points has no full support. */
static int sym_masses_partial(const Sx *src, const char *mu) {
    const Sx *ms = NULL, *on = NULL;
    static int depth = 0;   /* review-1 F4b: (Product m1 .. mk) has full support iff every factor has */
    for (size_t i = 2; src && i < src->n && depth < 8; i++) { const Sx *d = src->items[i];
        if (!sx_head_is(d, "Measure") || d->n < 3 || !sx_is_sym(d->items[1], mu)) continue;
        for (size_t k = 2; k < d->n; k++) if (sx_head_is(d->items[k], "Product")) {
            const Sx *pd = d->items[k]; int bad = 0; depth++;
            for (size_t j = 1; j < pd->n && !bad; j++) if (pd->items[j]->kind == SX_SYM) bad = sym_masses_partial(src, pd->items[j]->text);
            depth--; if (bad) return 1;
        }
    }
    for (size_t i = 2; src && i < src->n; i++) { const Sx *d = src->items[i];
        if (sx_head_is(d, "Measure") && d->n >= 3 && sx_is_sym(d->items[1], mu))
            for (size_t k = 2; k < d->n; k++) {
                if (sx_head_is(d->items[k], "Masses")) ms = d->items[k];
                if (sx_head_is(d->items[k], "On") && d->items[k]->n == 2) on = d->items[k];
            }
    }
    if (!ms || !on || on->items[1]->kind != SX_SYM) return 0;
    for (size_t j = 1; j < ms->n; j++) { const Sx *e = ms->items[j], *q = e && e->kind == SX_LIST && e->n == 2 ? e->items[1] : NULL;   /* review-1 F4: a listed point with mass 0 is no full support */
        if (q && sx_head_is(q, "Rat") && q->n == 3 && q->items[1]->kind == SX_SYM && !strcmp(q->items[1]->text, "0")) return 1; }
    for (size_t i = 2; i < src->n; i++) { const Sx *d = src->items[i];
        if (!sx_head_is(d, "Carrier") || d->n < 3 || !sx_is_sym(d->items[1], on->items[1]->text)) continue;
        for (size_t k = 2; k < d->n; k++) if (sx_head_is(d->items[k], "Enum") && ms->n < d->items[k]->n) return 1;   /* review-1 F4b */
        for (size_t k = 2; k < d->n; k++) { const Sx *of = d->items[k];
            if (!sx_head_is(of, "Of") || of->n != 2 || !sx_head_is(of->items[1], "BitVector") || of->items[1]->n != 2
                || of->items[1]->items[1]->kind != SX_SYM) continue;
            long bits = 0; const char *t = of->items[1]->items[1]->text;
            for (; *t >= '0' && *t <= '9'; t++) bits = bits * 10 + (*t - '0');
            if (*t || bits <= 0) return 0;
            if (bits >= 62) return 1;
            return (long)(ms->n - 1) < (1L << bits);
        }
    }
    return 0;
}
static Sx *sym_req_clock_rates(DcRun *r, const SymMod *S, const Sx *q) {
    DcModule *m = r->m; const char *h = "ClockRates", *mn; char err[256];
    DcScope sc = { "M7-ClockRates", -1, "", NULL };
    if (sname(q, 1, &mn)) return dc_invalid(m, "%s: field machine missing or not a name", h);
    const Sx *un = sx_find(q, "Under", 2), *lib = sx_find(q, "Library", 2), *kd = sx_find(q, "Kind", 2);
    if (!un || un->n != 2 || un->items[1]->kind != SX_SYM) return dc_invalid(m, "%s: (Under Measure) is required", h);
    if (sym_masses_partial(m->source, un->items[1]->text))   /* M7 gate 6: refused as stated, not Unsupported */
        return dc_invalid(m, "%s: measure %s lacks full support on its carrier; clock-rate exactness needs a full-support product law", h, un->items[1]->text);
    if (!sym_uniform_measure(m->source, un->items[1]->text)) return dc_unsupported(m, "%s: only a declared (Uniform) measure is in the M7 fragment (product law with full support)", h);
    if (!lib || lib->n != 2 || !sx_is_sym(lib->items[1], "Coordinates")) return dc_unsupported(m, "%s: only (Library Coordinates) is in the M7 fragment", h);
    if (kd && (kd->n != 2 || !sx_is_sym(kd->items[1], "Mean"))) return dc_unsupported(m, "%s: only (Kind Mean) is in the M7 fragment", h);
    int mi = sfind_mach(S, mn);
    if (mi < 0) return dc_invalid(m, "%s: %s names no machine", h, mn);
    const SMach *M = &S->mach[mi];
    if (S->car[M->states].reach) return dc_unsupported(m, "%s: a machine on a reach carrier is outside M7 clock rates", h);
    int W = S->car[M->states].width;
    if (W < 1 || W > 52) return dc_unsupported(m, "%s: word width %d outside 1..52 (exact counting)", h, W);
    SymEnv E; if (senv_init(&E, W)) return dc_unsupported(m, "%s: out of memory", h);
    DcBddMgr *bm = E.bm; SymVal av[SYM_MAXP], ob[SYM_MAXP];
    static STest T[SYM_MAXT]; DcBdd cl[SYM_MAXCL]; int nt = 0, ncl = 1; cl[0] = 1;
    { int r = mach_acts(&E, S, M, av, err, sizeof err); if (r) { dc_bdd_free(bm); return r == -2 ? dc_unsupported(m, "%s: %s", h, err) : dc_invalid(m, "%s: %s", h, err); } }
    int rc = sym_refine(bm, S, M, av, ob, E.xv, T, &nt, cl, &ncl, err, sizeof err);
    if (rc == -2) { dc_bdd_free(bm); return dc_invalid(m, "%s: %s", h, err); }
    if (rc == -3) { dc_bdd_free(bm); return dc_unsupported(m, "%s: %s", h, err); }   /* outside the symbolic fragment */
    if (rc || dc_bdd_failed(bm)) { dc_bdd_free(bm); return dc_unsupported(m, "%s: more than %d classes, %d tests or BDD limit", h, SYM_MAXCL, SYM_MAXT); }
    Sx *rates = dc_form("Rates", NULL), *exact = dc_form("CoordinateSet", NULL);
    DcBdd sub[SYM_MAXW];
    for (int i = 0; i < W; i++) {
        for (int j = 0; j < W; j++) sub[j] = j == i ? dc_bdd_not(bm, E.xv[j]) : E.xv[j];
        double cnt = 0;
        for (int k = 0; k < ncl; k++) cnt += dc_bdd_satcount(bm, dc_bdd_and(bm, cl[k], dc_bdd_not(bm, dc_bdd_compose(bm, cl[k], sub))));
        unsigned long long n = (unsigned long long)cnt; int e = W;
        while (n && !(n & 1) && e > 0) { n >>= 1; e--; }
        if (!n) e = 0;
        char ns[32], ds[32]; snprintf(ns, sizeof ns, "%llu", n); snprintf(ds, sizeof ds, "%llu", 1ULL << e);
        sx_push(rates, dc_form("Rate", dc_form("Coordinate", dc_int(i), NULL), dc_form("Rat", dc_sym(ns), dc_sym(ds), NULL), NULL));
        if (n) sx_push(exact, dc_int(i));
    }
    int bad = dc_bdd_failed(bm); dc_bdd_free(bm);
    if (bad) { sx_free(rates); sx_free(exact); return dc_unsupported(m, "%s: BDD limit while counting flips", h); }
    Sx *val = dc_form("Value", dc_form("ClockRateTable", rates, dc_form("Exact", exact, NULL), dc_form("Classes", dc_int(ncl), NULL), NULL), NULL);
    Sx *ev = dc_form("Evidence", dc_form("Certificate", dc_form("Kind", dc_sym("ExactFlipCount"), NULL),
        dc_form("Hypotheses", dc_form("Law", dc_sym("ProductBernoulliFullSupport"), NULL), dc_form("Library", dc_sym("Coordinates"), NULL), NULL), NULL), NULL);
    return dc_envelope_scoped(m, VERDICT_HOLDS, 1, dc_claim_of(q, "Literal"), dc_form("Subject", dc_form("Machine", dc_sym(mn), NULL), NULL), val, ev, NULL, &sc);
}
static Sx *sym_policy(Sx *res) {
    Sx *au = res ? sx_find(res, "Assurance", 1) : NULL, *p = au ? sx_find(au, "Policy", 1) : NULL;
    if (p && p->n == 2) { sx_free(p->items[1]); p->items[1] = dc_sym("M3-SymbolicReplay"); }
    if (res && sym_res_words >= 0) {
        char nb[32]; snprintf(nb, sizeof nb, "%zu", sym_res_nodes);
        Sx *evd = sx_find(res, "Evidence", 1);   /* envelope fields are fixed (HEADS); Resources rides in Evidence */
        if (evd) sx_push(evd, dc_form("Resources", dc_form("ConcreteWords", dc_int(sym_res_words), NULL), dc_form("BddNodes", dc_sym(nb), NULL),
                             dc_form("CrossCheckWords", dc_int(sym_res_xcheck), NULL), dc_form("EnumeratedCarrier", dc_sym("False"), NULL), NULL));
    }
    return res;
}

/* NatArith twin self-check (review 1 finding 3).  The CNF twin (cnf_term) and the BDD encoding are
 * both read through the same obligations, so a wrong twin is self-consistent and the proof cannot
 * see it.  Before any symbolic request on a NatArith module, every map that mentions a NatArith head
 * and whose input carrier is at most 10 bits wide is checked on every input word: cnf_map on
 * constant literals (cnf_and/cnf_xor fold on +-tru, so no SAT call) must equal the independent
 * concrete evaluator sym_ceval, and the syntactic cone (sup_term) must be sound: flipping an input
 * bit outside output bit q's mask never changes bit q.  A failure answers Unsupported with the reason. */
static int nat_has(const Sx *t) {
    if (!t || t->kind != SX_LIST) return 0;
    if (t->n && t->items[0]->kind == SX_SYM && nat_symhead(t->items[0]->text)) return 1;
    for (size_t i = 0; i < t->n; i++) if (nat_has(t->items[i])) return 1;
    return 0;
}
static int nat_twin_check(const SymMod *S, char *err, size_t es) {
    for (int mi = 0; mi < S->nmap; mi++) {
        const SMap *mp = &S->map[mi];
        int W = S->car[mp->from].width, WO = S->car[mp->to].width;
        if (!nat_has(mp->body) || W > 10 || WO > SYM_MAXW || WO > 63) continue;
        MVal sup; int hs = !sup_term(mp->body, mp->var->text, W, &sup) && sup.w == WO;
        for (uint64_t x = 0; x < ((uint64_t)1 << W); x++) {
            uint64_t v, cv = 0; int w, vec[SYM_MAXW]; Cnf c; CVal o;
            if (sym_ceval(mp->body, mp->var->text, x, W, &v, &w)) break;   /* outside the concrete fragment: Unsupported later */
            v &= cmask(WO);
            if (cnf_init(&c, W)) { cnf_free(&c); break; }
            for (int k = 0; k < W; k++) vec[k] = ((x >> k) & 1) ? c.tru : -c.tru;
            int r = cnf_map(&c, S, mi, vec, &o), ok = !r && !c.bad;
            for (int k = 0; ok && k < WO; k++) { if (o.b[k] == c.tru) cv |= (uint64_t)1 << k; else if (o.b[k] != -c.tru) ok = 0; }
            cnf_free(&c);
            if (r) break;   /* outside the CNF fragment: sym_term answers Unsupported for the same form */
            if (!ok || cv != v) { snprintf(err, es, "map %s at word %llu: concrete evaluator %llu, CNF twin %s%llu", mp->name,
                                           (unsigned long long)x, (unsigned long long)v, ok ? "" : "non-constant ", (unsigned long long)cv); return -1; }
            if (hs) for (int q = 0; q < WO; q++) for (int j = 0; j < W; j++) if (!((sup.m[q] >> j) & 1)) {
                uint64_t v2; int w2;
                if (!sym_ceval(mp->body, mp->var->text, x ^ ((uint64_t)1 << j), W, &v2, &w2) && (((v2 >> q) ^ (v >> q)) & 1)) {
                    snprintf(err, es, "map %s: output bit %d depends on input bit %d outside its cone (word %llu)", mp->name, q, j, (unsigned long long)x); return -1; }
            }
        }
    }
    return 0;
}

/* ---- part 5b (T-SYM): InduceExact, Defects and behavioral refutation on a projection encoding ----
 * A projection encoding (Gather, Slice of distinct state bits P) has non-empty fibers, and a
 * function of the state is constant on every fiber iff its support lies in P.  For a vector V
 * of such functions, Bad(x) = some bit k with V_k(x) and (exists free. not V_k), or the dual:
 * x has a fiber partner y with V(y) != V(x).  The least x in any Bad, then the least partner
 * y, then the first vector, is the canonical witness (the M0 order: least pair, first label).
 * Checked answers carry one two-copy CNF (same code, some observation or updated code bit
 * differs) whose unsatisfiability is proved by cadical and replayed by cake_lpr. */
static const char *GKN_SYM[3] = {"Current", "Update", "Behavioral"};
#define SYM_BEH_REFUTE_DEPTH 2   /* longest word tried when a behavioral claim is refuted without the partition */
typedef struct { DcBdd v[SYM_MAXW]; int w, port, nw, word[SYM_BEH_REFUTE_DEPTH]; } PVec;
static int pvec_projected(const DcBddMgr *bm, const PVec *V, const unsigned char *used, int W, unsigned char *sup) {
    for (int k = 0; k < V->w; k++) { memset(sup, 0, (size_t)W); dc_bdd_support(bm, V->v[k], sup);
        for (int i = 0; i < W; i++) if (sup[i] && !used[i]) return 0; }
    return 1;
}
static DcBdd pvec_bad(DcBddMgr *bm, const PVec *V, const unsigned char *used, int W, unsigned char *sup) {
    DcBdd B = 0;
    for (int k = 0; k < V->w; k++) {
        memset(sup, 0, (size_t)W); dc_bdd_support(bm, V->v[k], sup);
        int free_ = 0; for (int i = 0; i < W; i++) if (sup[i] && !used[i]) free_ = 1;
        if (!free_) continue;
        DcBdd e1 = V->v[k], e0 = dc_bdd_not(bm, V->v[k]);
        for (int i = 0; i < W; i++) if (sup[i] && !used[i]) { e1 = dc_bdd_exists(bm, e1, i); e0 = dc_bdd_exists(bm, e0, i); }
        B = dc_bdd_or(bm, B, dc_bdd_or(bm, dc_bdd_and(bm, V->v[k], e0), dc_bdd_and(bm, dc_bdd_not(bm, V->v[k]), e1)));
    }
    return B;
}
/* least pair over vectors V[0..n); returns the vector index, -1 when every vector is fiber-constant */
static int pvec_least(SymEnv *E, const PVec *V, int n, const unsigned char *used, uint64_t *x, uint64_t *y) {
    DcBddMgr *bm = E->bm; int W = E->W, best = -1; unsigned char sup[SYM_MAXW]; uint64_t bx = 0, by = 0, w;
    for (int i = 0; i < n; i++) {
        if (pvec_projected(bm, &V[i], used, W, sup)) continue;
        if (dc_bdd_min_word(bm, pvec_bad(bm, &V[i], used, W, sup), &w) && (best < 0 || w < bx)) { bx = w; best = i; }
    }
    if (best < 0) return -1;
    best = -1; DcBdd F = 1;
    for (int i = 0; i < W; i++) if (used[i]) F = dc_bdd_and(bm, F, ((bx >> i) & 1) ? E->xv[i] : dc_bdd_not(bm, E->xv[i]));
    for (int i = 0; i < n; i++) {
        DcBdd D = 0;
        for (int k = 0; k < V[i].w; k++) D = dc_bdd_or(bm, D, dc_bdd_eval(bm, V[i].v[k], bx) ? dc_bdd_not(bm, V[i].v[k]) : V[i].v[k]);
        if (dc_bdd_min_word(bm, dc_bdd_and(bm, F, D), &w) && (best < 0 || w < by)) { by = w; best = i; }
    }
    *x = bx; *y = by; return best;
}
static uint64_t proj_code(const int *pv, int ew, uint64_t s) { uint64_t c = 0; for (int j = 0; j < ew; j++) c |= ((s >> pv[j]) & 1) << j; return c; }
static Sx *u64sym(uint64_t v) { char b[32]; snprintf(b, sizeof b, "%llu", (unsigned long long)v); return dc_sym(b); }
/* Two-copy CNF: same code and (some observation bit differs, or with upd: some action's code bit differs). */
static int sym_cnf_induce(Cnf *c, const SymMod *S, const SMach *M, const int *pv, int ew, int upd, int withobs, int *goal) {
    int W = S->car[M->states].width, xv[SYM_MAXW], yv[SYM_MAXW];
    if (cnf_init(c, 2 * W)) return -1;
    for (int i = 0; i < W; i++) { xv[i] = i + 1; yv[i] = W + i + 1; }
    int Tr = c->tru, same = Tr, viol = -Tr;
    for (int j = 0; j < ew; j++) same = cnf_and(c, same, -cnf_xor(c, xv[pv[j]], yv[pv[j]]));
    for (int p = 0; withobs && p < M->nobs; p++) {
        CVal ox, oy; if (cnf_map(c, S, M->obs[p].map, xv, &ox) || cnf_map(c, S, M->obs[p].map, yv, &oy)) return -1;
        for (int k = 0; k < ox.w; k++) viol = cnf_or(c, viol, cnf_xor(c, ox.b[k], oy.b[k]));
    }
    for (int a = 0; upd && a < M->nact; a++) {
        CVal ax, ay; if (cnf_map(c, S, M->act[a].map, xv, &ax) || cnf_map(c, S, M->act[a].map, yv, &ay) || ax.w != W || ay.w != W) return -1;
        for (int j = 0; j < ew; j++) viol = cnf_or(c, viol, cnf_xor(c, ax.b[pv[j]], ay.b[pv[j]]));
    }
    *goal = cnf_and(c, same, viol);
    return c->bad ? -1 : 0;
}
static Sx *sym_proof_form(const char *pdg) {
    return dc_form("Proof", dc_form("Solver", dc_sym("cadical-3.0.1"), NULL), dc_form("Format", dc_sym("LRAT"), NULL),
                   dc_form("Checker", dc_sym("cake_lpr-033aad5"), NULL), dc_form("SolverSha256", sx_str(sym_sol_sha), NULL), dc_form("CheckerSha256", sx_str(sym_chk_sha), NULL),
                   dc_form("CnfSha256", sx_str(pdg), NULL), dc_form("Generator", dc_sym("dcalc-symgen"), dc_sym(SYM_GEN_VERSION), NULL), NULL);
}
/* behavioral refutation: words of length 0..SYM_BEH_REFUTE_DEPTH, shortest first; returns the vector or -1 */
static int proj_beh_search(SymEnv *E, const SMach *M, const SymVal *av, const SymVal *ob, const unsigned char *used, PVec **pv_out, uint64_t *x, uint64_t *y) {
    int n1 = M->nobs, cap = M->nobs; for (int d = 0; d < SYM_BEH_REFUTE_DEPTH; d++) cap *= M->nact > 0 ? M->nact : 1;
    PVec *prev = calloc((size_t)n1, sizeof *prev), *cur = NULL; int np = n1, hit = -1;
    if (!prev) return -2;
    for (int p = 0; p < M->nobs; p++) { prev[p].w = ob[p].w; prev[p].port = p; prev[p].nw = 0; memcpy(prev[p].v, ob[p].b, sizeof(DcBdd) * (size_t)ob[p].w); }
    for (int d = 0; ; d++) {
        if ((hit = pvec_least(E, prev, np, used, x, y)) >= 0 || dc_bdd_failed(E->bm)) break;
        if (d == SYM_BEH_REFUTE_DEPTH) break;
        if (!(cur = calloc((size_t)np * (size_t)M->nact + 1, sizeof *cur))) { free(prev); return -2; }
        int nc = 0;   /* word a.w' : observe after a then w'; vector = V_{w'} composed with a */
        for (int a = 0; a < M->nact; a++) for (int i = 0; i < np; i++) {
            PVec *c = &cur[nc++]; *c = prev[i]; c->nw = prev[i].nw + 1; c->word[0] = a;
            for (int k = 0; k < prev[i].nw; k++) c->word[k + 1] = prev[i].word[k];
            for (int k = 0; k < c->w; k++) c->v[k] = dc_bdd_compose(E->bm, prev[i].v[k], av[a].b);
        }
        free(prev); prev = cur; np = nc; cur = NULL;
    }
    (void)cap;
    if (hit >= 0) { *pv_out = malloc(sizeof **pv_out); if (*pv_out) **pv_out = prev[hit]; }
    free(prev); return hit;
}
static Sx *sym_req_proj(DcRun *r, const SymMod *S, const Sx *q, const char *h, int slot, const char *why_wide) {
    DcModule *m = r->m; const char *rn, *mn, *en; char err[256]; int mi, ei;
    int ind = !strcmp(h, "InduceExact"), def = !strcmp(h, "Defects"), meas = !strcmp(h, "MeasureBehavioral");
    if (sname(q, 1, &rn)) return dc_invalid(m, "%s: field representation missing or not a name", h);
    if (q->n > 2) return dc_unsupported(m, "%s: extra fields are outside the M3 symbolic engine", h);
    const Sx *rd = sfind_decl(S, rn);
    if (!rd || !sx_head_is(rd, "Representation")) return dc_invalid(m, "%s: %s names no Representation", h, rn);
    if (sname(sfield(rd, "Of"), 1, &mn) || (mi = sfind_mach(S, mn)) < 0) return dc_invalid(m, "Representation %s: (Of Machine) names no machine", rn);
    if (sname(sfield(rd, "Encode"), 1, &en) || (ei = sfind_map(S, en)) < 0) return dc_invalid(m, "Representation %s: (Encode map) names no map", rn);
    for (size_t k = 2; k < rd->n; k++)
        if (!sx_head_is(rd->items[k], "Of") && !sx_head_is(rd->items[k], "Encode"))
            return dc_unsupported(m, "Representation %s: fields other than Of/Encode are outside the M3 symbolic engine", rn);
    const SMach *M = &S->mach[mi]; int W = S->car[M->states].width;
    if (S->car[M->states].reach) return dc_unsupported(m, "%s: a machine on a reach carrier is outside this step of M3", h);
    if (S->car[S->map[ei].from].width != W) return dc_invalid(m, "Representation %s: encode map is not on the machine states", rn);
    int ew = S->car[S->map[ei].to].width;
    if (ew > SYM_NOW_PROJ_MAXW) return dc_unsupported(m, "%s: a projection encoding wider than %d bits is outside this step of M3 (SYM_NOW_PROJ_MAXW)", h, SYM_NOW_PROJ_MAXW);
    SymEnv E; if (senv_init(&E, W)) return dc_unsupported(m, "%s: out of memory", h);
    DcBddMgr *bm = E.bm; static SymVal av[SYM_MAXP], ob[SYM_MAXP]; SymVal enc;
    { int rc = sym_apply(bm, S, ei, E.xv, &enc, err, sizeof err); if (!rc) rc = mach_acts(&E, S, M, av, err, sizeof err);
      for (int p = 0; p < M->nobs && !rc; p++) rc = sym_apply(bm, S, M->obs[p].map, E.xv, &ob[p], err, sizeof err);
      if (rc) { dc_bdd_free(bm); return rc == -2 ? dc_unsupported(m, "%s: %s", h, err) : dc_invalid(m, "%s: %s", h, err); } }
    int pv[SYM_MAXW]; unsigned char used[SYM_MAXW] = {0};
    for (int k = 0; k < ew; k++) {
        pv[k] = -1; for (int v = 0; v < W; v++) if (enc.b[k] == E.xv[v]) pv[k] = v;
        if (pv[k] < 0 || used[pv[k]]) { dc_bdd_free(bm);
            return dc_unsupported(m, "%s: %san encoding that is not a projection of distinct state bits is outside this step of M3", h, why_wide ? why_wide : ""); }
        used[pv[k]] = 1;
    }
    /* Current vectors (one per port), Update vectors (the updated code, one per action) */
    PVec *V = calloc((size_t)(M->nobs + M->nact) + 1, sizeof *V); if (!V) { dc_bdd_free(bm); return dc_unsupported(m, "%s: out of memory", h); }
    for (int p = 0; p < M->nobs; p++) { V[p].w = ob[p].w; V[p].port = p; memcpy(V[p].v, ob[p].b, sizeof(DcBdd) * (size_t)ob[p].w); }
    for (int a = 0; a < M->nact; a++) { PVec *u = &V[M->nobs + a]; u->w = ew; u->port = -1; u->nw = 1; u->word[0] = a; for (int j = 0; j < ew; j++) u->v[j] = av[a].b[pv[j]]; }
    uint64_t cx = 0, cy = 0, ux = 0, uy = 0, bx = 0, by = 0;
    int ic = -1, iu = -1, ib = -1; PVec *bv = NULL;
    if (!meas && strcmp(h, "CheckBehavioral")) {
        ic = pvec_least(&E, V, M->nobs, used, &cx, &cy);
        if (!(ind && ic >= 0)) iu = pvec_least(&E, V + M->nobs, M->nact, used, &ux, &uy);
    }
    int acting = 0;
    if (ind && ic < 0 && iu < 0) for (int a = 0; a < M->nact; a++) { int moves = 0; for (int j = 0; j < ew; j++) if (av[a].b[pv[j]] != E.xv[pv[j]]) moves = 1; acting += moves; }
    if (!ind && (!def || ic >= 0 || iu >= 0)) { ib = proj_beh_search(&E, M, av, ob, used, &bv, &bx, &by); if (ib == -2) { free(V); dc_bdd_free(bm); return dc_unsupported(m, "%s: out of memory", h); } }
    int failed = dc_bdd_failed(bm); sym_res_nodes = dc_bdd_nodes(bm); dc_bdd_free(bm);
    if (failed) { free(V); free(bv); return dc_unsupported(m, "%s: BDD node limit reached", h); }
    DcScope sc = { "M3-SymbolicBitVector", -1, "", NULL };
    Sx *claim = dc_form("Claim", sx_copy(q), NULL);
    Sx *subj = dc_form("Subject", dc_form("Representation", dc_sym(rn), NULL), dc_form("Machine", dc_sym(mn), NULL), NULL);
    /* witnesses, each replayed on the concrete evaluator */
    Sx *wc = NULL, *wu = NULL, *wb = NULL; int rep = 1;
    if (ic >= 0) { int p = V[ic].port; uint64_t ox = 0, oy = 0;
        int ok = !cmap(S, M->obs[p].map, cx, &ox) && !cmap(S, M->obs[p].map, cy, &oy) && ox != oy && proj_code(pv, ew, cx) == proj_code(pv, ew, cy);
        rep &= ok;
        wc = dc_form("CurrentWitness", dc_form("Pair", u64sym(cx), u64sym(cy), NULL), dc_form("Observe", dc_sym(M->obs[p].name), NULL),
                     dc_form("Codes", u64sym(proj_code(pv, ew, cx)), u64sym(proj_code(pv, ew, cy)), NULL), dc_form("Left", u64sym(ox), NULL), dc_form("Right", u64sym(oy), NULL), NULL); }
    if (iu >= 0) { int a = V[M->nobs + iu].word[0]; uint64_t ax = 0, ay = 0;
        int ok = !cmap(S, M->act[a].map, ux, &ax) && !cmap(S, M->act[a].map, uy, &ay) && proj_code(pv, ew, ux) == proj_code(pv, ew, uy) && proj_code(pv, ew, ax) != proj_code(pv, ew, ay);
        rep &= ok;
        wu = dc_form("UpdateWitness", dc_form("Pair", u64sym(ux), u64sym(uy), NULL), dc_form("Action", dc_sym(M->act[a].name), NULL),
                     dc_form("Codes", u64sym(proj_code(pv, ew, ux)), u64sym(proj_code(pv, ew, uy)), NULL),
                     dc_form("Left", u64sym(proj_code(pv, ew, ax)), NULL), dc_form("Right", u64sym(proj_code(pv, ew, ay)), NULL), NULL); }
    if (ib >= 0 && bv) { Sx *wd = dc_form("Word", NULL); for (int k = 0; k < bv->nw; k++) sx_push(wd, dc_sym(M->act[bv->word[k]].name));
        rep &= sym_replay_pair(S, M, ei, bx, by, bv->word, bv->nw, bv->port);
        wb = dc_form("Witness", dc_form("Pair", u64sym(bx), u64sym(by), NULL), wd, dc_form("Observe", dc_sym(M->obs[bv->port].name), NULL), NULL); }
    free(V); free(bv);
    const char *nrep = rep ? NULL : "witness did not replay on the concrete evaluator";
    if (ind && (wc || wu)) {
        int cur = wc != NULL;
        return dc_envelope_scoped(m, VERDICT_FAILS, rep, claim, subj,
            dc_form("Value", dc_form("Refutation", dc_form("Obligation", dc_sym(cur ? "Current" : "Update"), NULL), NULL), NULL),
            dc_form("Evidence", dc_form("Obligation", dc_sym(cur ? "Current" : "Update"), dc_form("Repr", dc_sym(rn), NULL), NULL), dc_form("Witness", cur ? wc : wu, NULL), NULL), nrep, &sc);
    }
    if (!ind && !def) {   /* CheckBehavioral / MeasureBehavioral, refutation only */
        if (!wb) { sx_free(claim); sx_free(subj);
            return dc_unsupported(m, "%s: %sno separating word of length <= %d on the projection (SYM_BEH_REFUTE_DEPTH); a behavioral proof is outside this step of M3", h, why_wide ? why_wide : "", SYM_BEH_REFUTE_DEPTH); }
        Sx *val = meas ? dc_form("Value", dc_form("DefectMeasurement", dc_form("Defect", dc_form("Interval", dc_int(1), dc_int(1), NULL), NULL),
                                                  dc_form("Kind", dc_sym("Behavioral"), NULL), dc_form("Equality", dc_sym("Exact"), NULL), sx_copy(wb), NULL), NULL)
                       : dc_form("Value", dc_form("Refuted", sx_copy(wb), NULL), NULL);
        return dc_envelope_scoped(m, meas ? VERDICT_HOLDS : VERDICT_FAILS, rep, claim, subj, val, dc_form("Evidence", wb, NULL), nrep, &sc);
    }
    int dn = wc != NULL, du = wu != NULL, db = wb != NULL;
    if (def && (dn || du) && !db) { sx_free(claim); sx_free(subj); if (wc) sx_free(wc); if (wu) sx_free(wu);
        return dc_unsupported(m, "Defects: behavioral defect: no separating word of length <= %d on the projection (SYM_BEH_REFUTE_DEPTH); a behavioral proof is outside this step of M3", SYM_BEH_REFUTE_DEPTH); }
    /* zero parts are proved: same code and (observation differs, if Current is zero [, or an updated code differs, if Update is zero]) is UNSAT */
    Sx *ev = dc_form("Evidence", NULL), *val;
    if (ind) {
        char id[160]; snprintf(id, sizeof id, "(Output %s Machine)", slot >= 0 ? m->der[slot].name : "?");
        Sx *bits = dc_form("Bits", NULL); for (int j = 0; j < ew; j++) sx_push(bits, dc_int(pv[j]));
        sx_push(ev, dc_form("Certificate", dc_form("Kind", dc_sym("SymbolicProjection"), NULL), bits,
                            dc_form("Obligations", dc_sym("Current"), dc_sym("Update"), NULL), dc_form("ActingActions", dc_int(acting), dc_int(M->nact), NULL), NULL));
        val = dc_form("Value", dc_form("ExactAbstraction", dc_form("Defect", dc_form("Interval", dc_int(0), dc_int(0), NULL), NULL),
                      dc_form("Machine", dc_sym(id), NULL), dc_form("States", u64sym((uint64_t)1 << ew), NULL), dc_form("Encode", dc_sym(en), NULL), NULL), NULL);
    } else {
        Sx *d = dc_form("Defects", NULL); int dv[3] = { dn, du, db }; Sx *ws[3] = { wc, wu, wb };
        for (int k = 0; k < 3; k++) {
            sx_push(d, dc_form(GKN_SYM[k], dc_form("Interval", dc_int(dv[k]), dc_int(dv[k]), NULL), NULL));
            Sx *part = dc_form("Part", dc_sym(GKN_SYM[k]), NULL);
            if (ws[k]) sx_push(part, ws[k]);
            else sx_push(part, dc_form("Obligation", dc_sym(k == 0 ? "CurrentConstantOnFibers" : "Exact"), NULL));
            sx_push(ev, part);
        }
        sx_push(d, dc_form("Equality", dc_sym("Exact"), NULL)); val = dc_form("Value", d, NULL);
    }
    if (!ind && dn && du) return dc_envelope_scoped(m, VERDICT_HOLDS, rep, claim, subj, val, ev, nrep, &sc);   /* every part attained by a replayed witness */
    Cnf cn; int goal, pr = -1; char pdg[65] = "", why[160] = "proof not attempted";
    memset(&cn, 0, sizeof cn);
    if (sym_cnf_induce(&cn, S, M, pv, ew, ind || !du, ind || !dn, &goal) == 0) pr = sym_prove(&cn, goal, pdg, why, sizeof why); else snprintf(why, sizeof why, "CNF generation failed");
    cnf_free(&cn);
    if (pr == 0) { sx_free(val); sx_free(ev); sx_free(claim); sx_free(subj);
        return dc_unsupported(m, "%s: decision diagrams and SAT solver disagree (%s)", h, why); }
    if (pr == 1) { sx_push(ev, sym_proof_form(pdg)); return dc_envelope_scoped(m, VERDICT_HOLDS, rep, claim, subj, val, ev, nrep, &sc); }
    char buf[512], dg[65]; int bl = snprintf(buf, sizeof buf, "%s|%s|%s|%s|%s", m->digest, h, rn, mn, en); dc_sha256_hex(buf, (size_t)bl, dg);
    char rs[256]; snprintf(rs, sizeof rs, "decision-diagram answer; obligations not yet replayed by a checked proof (%s)", why);
    Sx *res = dc_envelope_scoped(m, VERDICT_HOLDS, rep, claim, subj, val, ev, rs, &sc);
    sym_set_conditional(res, dg); return res;
}

/* ---- part 4c (T-SYM): a discrete quotient past the cone enumeration: read-off tests ----
 * A test (word w, observation bit) reads off state bit i when obs(w(x)) = x_i (or its negation) for every word x.
 * Tests are searched backwards (front extension g = f o a) by a beam ranked by the fewest actions after which the
 * function can depend on x_i (a shortest-path bound over the update supports), then by its other support bits,
 * words up to SYM_READOFF_DEPTH, beam SYM_READOFF_BEAM; the search is a heuristic, the claim is not: each test is
 * proved by its own two-copy-free CNF (obs(w(x)) xor x_i unsatisfiable; cadical, replayed by cake_lpr).  When every
 * cone bit is read off, the quotient is discrete on the cone: 2^K classes on all words, and on a reach carrier the
 * number of reachable cone configurations, from a decision-diagram fixpoint (image by cofactors on the moved bits,
 * at most SYM_IMG_MAXMOVE per action) with a closure self-check. */
#define SYM_READOFF_DEPTH 6
#define SYM_READOFF_BEAM 16
#define SYM_IMG_MAXMOVE 12
typedef struct { DcBdd f; int port, bit, nw, word[SYM_READOFF_DEPTH], score; } RTest;
static int rt_dist[SYM_MAXW];   /* rt_dist[v]: fewest actions after which reading bit v depends on bit i */
static int rt_score(DcBddMgr *bm, DcBdd f, int W, int i, unsigned char *sup) {
    memset(sup, 0, (size_t)W); dc_bdd_support(bm, f, sup);
    int dmin = 1 << 20, s = 0;
    for (int v = 0; v < W; v++) if (sup[v]) { if (rt_dist[v] < dmin) dmin = rt_dist[v]; if (v != i) s++; }
    if (dmin >= (1 << 20)) return -1;   /* bit i never reaches this function */
    return dmin * 1000 + s;   /* nearest to reading bit i first, then fewest other bits */
}
static void rt_distances(DcBddMgr *bm, const SMach *M, const SymVal *av, int W, int i) {
    unsigned char sup[SYM_MAXW];
    for (int v = 0; v < W; v++) rt_dist[v] = v == i ? 0 : 1 << 20;
    for (int it = 0, ch = 1; ch && it < W; it++) { ch = 0;
        for (int a = 0; a < M->nact; a++) for (int v = 0; v < W; v++) {
            memset(sup, 0, (size_t)W); dc_bdd_support(bm, av[a].b[v], sup);
            for (int u = 0; u < W; u++) if (sup[u] && rt_dist[u] + 1 < rt_dist[v]) { rt_dist[v] = rt_dist[u] + 1; ch = 1; }
        } }
}
static int rt_cmp(const void *pa, const void *pb) { const RTest *a = pa, *b = pb; return a->score != b->score ? a->score - b->score : (a->nw - b->nw); }
static int readoff_search(SymEnv *E, const SMach *M, const SymVal *av, const SymVal *ob, int i, RTest *out, int *neg) {
    DcBddMgr *bm = E->bm; int W = E->W, nb = 0; unsigned char sup[SYM_MAXW];
    static RTest beam[SYM_READOFF_BEAM], cand[SYM_READOFF_BEAM * SYM_MAXP + SYM_MAXP * SYM_MAXW];
    DcBdd xi = E->xv[i], nxi = dc_bdd_not(bm, xi); int nc = 0;
    rt_distances(bm, M, av, W, i);
    for (int p = 0; p < M->nobs; p++) for (int k = 0; k < ob[p].w; k++) {
        RTest t; memset(&t, 0, sizeof t); t.f = ob[p].b[k]; t.port = p; t.bit = k;
        if (t.f == xi || t.f == nxi) { *out = t; *neg = t.f == nxi; return 1; }
        if ((t.score = rt_score(bm, t.f, W, i, sup)) >= 0 && nc < (int)(sizeof cand / sizeof *cand)) cand[nc++] = t;
    }
    for (int d = 0; ; d++) {
        qsort(cand, (size_t)nc, sizeof *cand, rt_cmp); nb = 0;
        for (int c = 0; c < nc && nb < SYM_READOFF_BEAM; c++) {
            int dup = 0; for (int b = 0; b < nb; b++) if (beam[b].f == cand[c].f) dup = 1;
            if (!dup) beam[nb++] = cand[c];
        }
        if (d == SYM_READOFF_DEPTH || !nb || dc_bdd_failed(bm)) return 0;
        nc = 0;
        for (int b = 0; b < nb; b++) for (int a = 0; a < M->nact; a++) {
            RTest t = beam[b]; t.f = dc_bdd_compose(bm, beam[b].f, av[a].b); if (t.f == beam[b].f) continue;
            for (int k = t.nw; k > 0; k--) { t.word[k] = t.word[k - 1]; }
            t.word[0] = a; t.nw++;
            if (t.f == xi || t.f == nxi) { *out = t; *neg = t.f == nxi; return 1; }
            if ((t.score = rt_score(bm, t.f, W, i, sup)) >= 0) cand[nc++] = t;
        }
    }
}
/* CNF: obs bit after the word, xor x_i (xnor when negated); unsatisfiable = the test reads off bit i */
static int sym_cnf_readoff(Cnf *c, const SymMod *S, const SMach *M, const RTest *t, int i, int neg, int *goal) {
    int W = S->car[M->states].width, xv[SYM_MAXW];
    if (cnf_init(c, W)) return -1;
    for (int v = 0; v < W; v++) xv[v] = v + 1;
    for (int k = 0; k < t->nw; k++) { CVal o; if (cnf_map(c, S, M->act[t->word[k]].map, xv, &o) || o.w != W) return -1; memcpy(xv, o.b, sizeof(int) * (size_t)W); }
    CVal o; if (cnf_map(c, S, M->obs[t->port].map, xv, &o) || t->bit >= o.w) return -1;
    *goal = cnf_xor(c, o.b[t->bit], neg ? -(i + 1) : (i + 1));
    return c->bad ? -1 : 0;
}
/* image of R under a deterministic action: OR over the old values v of the moved bits of R|v and (x_j <-> a_j|v) */
static DcBdd sym_image(DcBddMgr *bm, DcBdd R, const SymVal *a, const DcBdd *xv, int W, int *ok) {
    int mv[SYM_MAXW], nm = 0;
    for (int j = 0; j < W; j++) if (a->b[j] != xv[j]) mv[nm++] = j;
    if (nm > SYM_IMG_MAXMOVE) { *ok = 0; return 0; }
    DcBdd img = 0;
    for (uint32_t v = 0; v < ((uint32_t)1 << nm); v++) {
        DcBdd r = R; for (int k = 0; k < nm; k++) r = dc_bdd_restrict(bm, r, mv[k], (v >> k) & 1);
        if (!r) continue;
        for (int k = 0; k < nm; k++) {
            DcBdd f = a->b[mv[k]]; for (int k2 = 0; k2 < nm; k2++) f = dc_bdd_restrict(bm, f, mv[k2], (v >> k2) & 1);
            r = dc_bdd_and(bm, r, dc_bdd_not(bm, dc_bdd_xor(bm, xv[mv[k]], f)));
        }
        img = dc_bdd_or(bm, img, r);
    }
    return img;
}
static Sx *sym_cone_discrete(DcModule *m, const SymMod *S, const Sx *q, int slot, const SMach *M, SymEnv *E, const SymVal *av, const SymVal *ob,
                             const SMach *R, const SymVal *rav, uint64_t st, const int *pv, int K, char *why, size_t ws) {
    const char *h = "MinimizeForQueries"; DcBddMgr *bm = E->bm; int W = E->W;
    static RTest tests[SYM_MAXW]; int neg[SYM_MAXW];
    for (int j = 0; j < K; j++)
        if (!readoff_search(E, M, av, ob, pv[j], &tests[j], &neg[j])) {
            snprintf(why, ws, "no read-off test for state bit %d with words up to SYM_READOFF_DEPTH = %d (beam SYM_READOFF_BEAM = %d)", pv[j], SYM_READOFF_DEPTH, SYM_READOFF_BEAM);
            return NULL; }
    double classes = ldexp(1.0, K); int iters = 0;
    Sx *reach = NULL;
    if (R) {
        DcBdd Rch = word_bdd(E, st), fr = Rch; int ok = 1;
        while (fr && ok && !dc_bdd_failed(bm)) {
            DcBdd nw = 0; for (int a = 0; a < R->nact && ok; a++) nw = dc_bdd_or(bm, nw, sym_image(bm, fr, &rav[a], E->xv, W, &ok));
            fr = dc_bdd_and(bm, nw, dc_bdd_not(bm, Rch)); Rch = dc_bdd_or(bm, Rch, fr); iters++;
        }
        if (!ok) { snprintf(why, ws, "an action of the reach machine moves more than SYM_IMG_MAXMOVE = %d bits", SYM_IMG_MAXMOVE); return NULL; }
        for (int a = 0; a < R->nact && !dc_bdd_failed(bm); a++)
            if (dc_bdd_and(bm, sym_image(bm, Rch, &rav[a], E->xv, W, &ok), dc_bdd_not(bm, Rch))) { snprintf(why, ws, "internal check failed (reach set not closed)"); return NULL; }
        if (dc_bdd_failed(bm)) { snprintf(why, ws, "BDD node limit reached in the reach fixpoint"); return NULL; }
        unsigned char in[SYM_MAXW] = {0}; for (int j = 0; j < K; j++) in[pv[j]] = 1;
        DcBdd P = Rch; for (int v = 0; v < W; v++) if (!in[v]) P = dc_bdd_exists(bm, P, v);
        classes = dc_bdd_satcount(bm, P) / ldexp(1.0, W - K);
        reach = dc_form("Reach", dc_form("Iterations", dc_int(iters), NULL), dc_form("BddNodes", u64sym(dc_bdd_nodes(bm)), NULL), dc_form("SelfCheck", dc_sym("Closed"), NULL), NULL);
    }
    if (classes > 9007199254740992.0) { if (reach) sx_free(reach); snprintf(why, ws, "more than 2^53 classes"); return NULL; }
    Sx *tl = dc_form("Tests", NULL); int pr = 1; char wy[160] = "";
    for (int j = 0; j < K && pr == 1; j++) {
        Sx *wd = dc_form("Word", NULL); for (int k = 0; k < tests[j].nw; k++) sx_push(wd, dc_sym(M->act[tests[j].word[k]].name));
        Sx *t = dc_form("Test", dc_form("Bit", dc_int(pv[j]), NULL), wd, dc_form("Observe", dc_sym(M->obs[tests[j].port].name), dc_int(tests[j].bit), NULL),
                        dc_form("Reads", dc_sym(neg[j] ? "Negated" : "Plain"), NULL), NULL);
        Cnf cn; int goal; char pdg[65] = ""; memset(&cn, 0, sizeof cn);
        if (sym_cnf_readoff(&cn, S, M, &tests[j], pv[j], neg[j], &goal) == 0) pr = sym_prove(&cn, goal, pdg, wy, sizeof wy); else { pr = -1; snprintf(wy, sizeof wy, "CNF generation failed"); }
        cnf_free(&cn);
        if (pr == 1) sx_push(t, sym_proof_form(pdg));
        sx_push(tl, t);
    }
    if (pr == 0) { sx_free(tl); if (reach) sx_free(reach); snprintf(why, ws, "decision diagrams and SAT solver disagree on a read-off test (%s)", wy); return NULL; }
    /* The K read-off tests bound the classes from below (2^K); when the cone is narrower than the carrier, the upper
     * bound (the W - K bits outside the cone never matter, and a reach machine preserves the cone) is proved by the
     * same two-copy CNF as the cone enumeration, not taken from the BDD supports. */
    Sx *conex = NULL;
    if (pr == 1 && K < S->car[M->states].width) {
        int same = R && R->nact == M->nact; for (int a = 0; same && a < M->nact; a++) if (R->act[a].map != M->act[a].map) same = 0;
        Sx *cb = dc_form("Bits", NULL); for (int j = 0; j < K; j++) sx_push(cb, dc_int(pv[j]));
        conex = dc_form("ConeExact", cb, NULL);
        for (int pass = 0; pass < (R && !same ? 2 : 1) && pr == 1; pass++) {
            Cnf cn; int goal; char pdg[65] = ""; memset(&cn, 0, sizeof cn);
            if (sym_cnf_induce(&cn, S, pass ? R : M, pv, K, 1, !pass, &goal) == 0) pr = sym_prove(&cn, goal, pdg, wy, sizeof wy); else { pr = -1; snprintf(wy, sizeof wy, "CNF generation failed"); }
            cnf_free(&cn);
            if (pr == 1) sx_push(conex, sym_proof_form(pdg));
        }
        if (pr == 0) { sx_free(conex); sx_free(tl); if (reach) sx_free(reach); snprintf(why, ws, "decision diagrams and SAT solver disagree on the cone (%s)", wy); return NULL; }
    }
    char cb[48]; snprintf(cb, sizeof cb, "%.0f", classes);
    Sx *val = dc_form("Value", dc_form("Refinement", dc_form("Representation", dc_sym(slot >= 0 ? m->der[slot].name : "?"), NULL),
                      dc_form("Discrete", dc_sym("True"), NULL), dc_form("Classes", dc_sym(cb), NULL), dc_form("ConeBits", dc_int(K), NULL), NULL), NULL);
    Sx *cert = dc_form("Certificate", dc_form("Kind", dc_sym("ReadOffTests"), NULL), tl, NULL);
    if (conex) sx_push(cert, conex);
    if (reach) sx_push(cert, reach);
    Sx *ev = dc_form("Evidence", cert, NULL);
    DcScope sc = { "M3-SymbolicBitVector", -1, "", NULL };
    Sx *subj = dc_form("Subject", dc_form("Machine", dc_sym(M->name), NULL), NULL), *claim = dc_form("Claim", sx_copy(q), NULL);
    sym_res_nodes = dc_bdd_nodes(bm);
    if (pr == 1) return dc_envelope_scoped(m, VERDICT_HOLDS, 1, claim, subj, val, ev, NULL, &sc);
    char buf[512], dg[65]; int bl = snprintf(buf, sizeof buf, "%s|%s|%s|discrete", m->digest, h, M->name); dc_sha256_hex(buf, (size_t)bl, dg);
    char rs[256]; snprintf(rs, sizeof rs, "decision-diagram answer; read-off tests not yet replayed by a checked proof (%s)", wy);
    Sx *res = dc_envelope_scoped(m, VERDICT_HOLDS, 1, claim, subj, val, ev, rs, &sc);
    sym_set_conditional(res, dg); return res;
}

/* ---- part 4b (T-SYM): MinimizeForQueries past the partition engine, on the observation cone ----
 * The cone is the least set of state bits containing the supports of the observations and closed under the
 * supports of every action's update of a cone bit (BDD supports, exact).  Two-copy CNF: words agreeing on the
 * cone have equal observations and successors agreeing on the cone (cadical, replayed by cake_lpr): the
 * projection is an exact abstraction, so the coarsest stable partition is computed on the 2^K cone
 * configurations, enumerated explicitly (Moore rounds), up to SYM_CONE_ENUM_MAXW bits.  On a reach carrier
 * the reach machine must preserve the cone (same proof shape); the reachable cone configurations are then
 * the closure of the projected start word under the sliced actions.  An independent pass checks stability. */
#define SYM_CONE_ENUM_MAXW 18
static uint32_t *cq_blk; static uint32_t **cq_succ; static int cq_na; static const uint64_t *cq_ov; static int cq_oom; static int cq_oom;
static int cq_cmp_ov(const void *pa, const void *pb) {
    uint32_t a = *(const uint32_t *)pa, b = *(const uint32_t *)pb;
    if (cq_ov[a] != cq_ov[b]) return cq_ov[a] < cq_ov[b] ? -1 : 1;
    return a < b ? -1 : a > b;
}
static int cq_eq(uint32_t a, uint32_t b) {
    if (cq_blk[a] != cq_blk[b]) return 0;
    for (int k = 0; k < cq_na; k++) if (cq_blk[cq_succ[k][a]] != cq_blk[cq_succ[k][b]]) return 0;
    return 1;
}
/* blk := ids of nb renumbered by least member (scope states only) */
static void cq_canon(const uint32_t *nb, uint32_t *blk, const unsigned char *mask, uint32_t n) {
    uint32_t *map = malloc((size_t)n * sizeof *map), next = 0; if (!map) { cq_oom = 1; return; }
    for (uint32_t i = 0; i < n; i++) map[i] = UINT32_MAX;
    for (uint32_t s = 0; s < n; s++) if (mask[s]) { if (map[nb[s]] == UINT32_MAX) map[nb[s]] = next++; blk[s] = map[nb[s]]; }
    free(map);
}
static int cq_cmp(const void *pa, const void *pb) {
    uint32_t a = *(const uint32_t *)pa, b = *(const uint32_t *)pb;
    if (cq_blk[a] != cq_blk[b]) return cq_blk[a] < cq_blk[b] ? -1 : 1;
    for (int k = 0; k < cq_na; k++) { uint32_t x = cq_blk[cq_succ[k][a]], y = cq_blk[cq_succ[k][b]]; if (x != y) return x < y ? -1 : 1; }
    return a < b ? -1 : a > b;
}
static uint64_t cone_of(DcBddMgr *bm, int W, const SymVal *ob, int nobs, const SymVal *av, int nact, uint64_t cone) {
    unsigned char sup[SYM_MAXW]; uint64_t prev;
    for (int p = 0; p < nobs; p++) for (int k = 0; k < ob[p].w; k++) { memset(sup, 0, sizeof sup); dc_bdd_support(bm, ob[p].b[k], sup); for (int i = 0; i < W; i++) if (sup[i]) cone |= (uint64_t)1 << i; }
    do { prev = cone;
        for (int a = 0; a < nact; a++) for (int j = 0; j < W; j++) if ((cone >> j) & 1) {
            memset(sup, 0, sizeof sup); dc_bdd_support(bm, av[a].b[j], sup); for (int i = 0; i < W; i++) if (sup[i]) cone |= (uint64_t)1 << i; }
    } while (cone != prev);
    return cone;
}
static Sx *sym_req_cone(DcRun *r, const SymMod *S, const Sx *q, int slot, int mi, const char *why) {
    DcModule *m = r->m; const char *h = "MinimizeForQueries"; char err[256]; const SMach *M = &S->mach[mi]; int W = S->car[M->states].width;
    SymEnv E; if (senv_init(&E, W)) return dc_unsupported(m, "%s: out of memory", h);
    DcBddMgr *bm = E.bm; static SymVal av[SYM_MAXP], ob[SYM_MAXP], rav[SYM_MAXP]; const SMach *R = NULL; uint64_t st = 0;
    { int rc = mach_acts(&E, S, M, av, err, sizeof err);
      for (int p = 0; p < M->nobs && !rc; p++) rc = sym_apply(bm, S, M->obs[p].map, E.xv, &ob[p], err, sizeof err);
      if (!rc && S->car[M->states].reach) {
          const Sx *rf = S->car[M->states].reach; int ri = sfind_mach(S, rf->items[1]->text);
          if (ri < 0 || !lit_of(rf->items[2]->items[1], &st)) { dc_bdd_free(bm); return dc_invalid(m, "carrier %s: bad (Reach Machine (From word))", S->car[M->states].name); }
          R = &S->mach[ri]; rc = mach_acts(&E, S, R, rav, err, sizeof err);
      }
      if (rc) { dc_bdd_free(bm); return rc == -2 ? dc_unsupported(m, "%s: %s", h, err) : dc_invalid(m, "%s: %s", h, err); } }
    uint64_t cone = cone_of(bm, W, ob, M->nobs, av, M->nact, 0);
    if (R && cone_of(bm, W, ob, 0, rav, R->nact, cone) != cone) { dc_bdd_free(bm);
        return dc_unsupported(m, "%s: %sthe reach machine %s does not preserve the observation cone; outside this step of M3", h, why, R->name); }
    int K = 0, pv[SYM_MAXW], obw = 0; for (int i = 0; i < W; i++) if ((cone >> i) & 1) pv[K++] = i;
    for (int p = 0; p < M->nobs; p++) obw += ob[p].w;
    if (K > SYM_CONE_ENUM_MAXW || obw > 64) {   /* past the enumeration: a discrete quotient by read-off tests, else refused */
        char dw[256] = "";
        Sx *dres = K > SYM_CONE_ENUM_MAXW && obw <= 64 ? sym_cone_discrete(m, S, q, slot, M, &E, av, ob, R, rav, st, pv, K, dw, sizeof dw) : NULL;
        dc_bdd_free(bm); if (dres) return dres;
        return dc_unsupported(m, "%s: %sthe observation cone has %d state bits; cones wider than SYM_CONE_ENUM_MAXW = %d bits are not enumerated%s%s", h, why, K, SYM_CONE_ENUM_MAXW, dw[0] ? ", and the quotient is not shown discrete: " : "", dw); }
    uint32_t n = (uint32_t)1 << K; int na = 0, nra = 0, ida[SYM_MAXP], idr[SYM_MAXP];
    for (int a = 0; a < M->nact; a++) { int mv = 0; for (int j = 0; j < K; j++) if (av[a].b[pv[j]] != E.xv[pv[j]]) mv = 1; if (mv) ida[na++] = a; }
    for (int a = 0; R && a < R->nact; a++) { int mv = 0; for (int j = 0; j < K; j++) if (rav[a].b[pv[j]] != E.xv[pv[j]]) mv = 1; if (mv) idr[nra++] = a; }
    uint32_t **succ = calloc((size_t)na + 1, sizeof *succ), *blk = malloc(n * sizeof *blk), *nb = malloc(n * sizeof *nb), *ix = malloc(n * sizeof *ix);
    uint64_t *ov = malloc(n * sizeof *ov); unsigned char *mask = calloc(n, 1); uint32_t *queue = malloc(n * sizeof *queue);
    int oom = !succ || !blk || !nb || !ix || !ov || !mask || !queue;
    for (int k = 0; k < na && !oom; k++) if (!(succ[k] = malloc(n * sizeof **succ))) oom = 1;
    #define CQ_FREE() do { if (succ) for (int k_ = 0; k_ < na; k_++) free(succ[k_]); free(succ); free(blk); free(nb); free(ix); free(ov); free(mask); free(queue); } while (0)
    if (oom) { CQ_FREE(); dc_bdd_free(bm); return dc_unsupported(m, "%s: out of memory enumerating %u cone configurations", h, n); }
    for (uint32_t s = 0; s < n; s++) {
        uint64_t x = 0, o = 0; int ob_ = 0; for (int j = 0; j < K; j++) x |= (uint64_t)((s >> j) & 1) << pv[j];
        for (int p = 0; p < M->nobs; p++) for (int k = 0; k < ob[p].w; k++) o |= (uint64_t)dc_bdd_eval(bm, ob[p].b[k], x) << ob_++;
        ov[s] = o;
        for (int k = 0; k < na; k++) { uint32_t t = 0; for (int j = 0; j < K; j++) t |= (uint32_t)dc_bdd_eval(bm, av[ida[k]].b[pv[j]], x) << j; succ[k][s] = t; }
    }
    uint32_t nreach = n;
    if (R) {   /* reachable cone configurations: closure of the projected start under the sliced reach actions */
        uint32_t s0 = 0, qh = 0, qt = 0; for (int j = 0; j < K; j++) s0 |= (uint32_t)((st >> pv[j]) & 1) << j;
        mask[s0] = 1; queue[qt++] = s0;
        while (qh < qt) { uint32_t s = queue[qh++]; uint64_t x = 0; for (int j = 0; j < K; j++) x |= (uint64_t)((s >> j) & 1) << pv[j];
            for (int k = 0; k < nra; k++) { uint32_t t = 0; for (int j = 0; j < K; j++) t |= (uint32_t)dc_bdd_eval(bm, rav[idr[k]].b[pv[j]], x) << j;
                if (!mask[t]) { mask[t] = 1; queue[qt++] = t; } } }
        nreach = qt;
    } else memset(mask, 1, n);
    int failed = dc_bdd_failed(bm); size_t nodes = dc_bdd_nodes(bm);
    /* Moore rounds; states outside the scope carry block UINT32_MAX and are never counted */
    uint32_t cnt = 0, ncl = 0, rounds = 0; cq_oom = 0; cq_oom = 0;
    for (uint32_t s = 0; s < n; s++) if (mask[s]) ix[cnt++] = s;
    cq_ov = ov; qsort(ix, cnt, sizeof *ix, cq_cmp_ov);
    for (uint32_t s = 0; s < n; s++) blk[s] = UINT32_MAX;
    for (uint32_t i = 0; i < cnt; i++) { if (i && ov[ix[i]] != ov[ix[i - 1]]) ncl++; nb[ix[i]] = ncl; }
    ncl = cnt ? ncl + 1 : 0; cq_canon(nb, blk, mask, n);
    cq_blk = blk; cq_succ = succ; cq_na = na;
    for (;;) {
        qsort(ix, cnt, sizeof *ix, cq_cmp);
        uint32_t c = 0;
        for (uint32_t i = 0; i < cnt; i++) { if (i && !cq_eq(ix[i], ix[i - 1])) c++; nb[ix[i]] = c; }
        c = cnt ? c + 1 : 0;
        if (c == ncl) break;
        cq_canon(nb, blk, mask, n); ncl = c; rounds++;
    }
    /* independent self-check: every member agrees with its class's least member on the observations and on
     * the classes of its successors (stability); the classes cover the scope */
    int ok = !failed && !cq_oom; uint32_t *rep = nb;   /* reuse: rep[class] = least member */
    for (uint32_t c = 0; c < ncl; c++) rep[c] = UINT32_MAX;
    for (uint32_t s = 0; s < n && ok; s++) if (mask[s]) { if (blk[s] >= ncl) ok = 0; else if (rep[blk[s]] == UINT32_MAX) rep[blk[s]] = s; }
    for (uint32_t s = 0; s < n && ok; s++) if (mask[s]) {
        uint32_t t = rep[blk[s]]; if (ov[s] != ov[t]) ok = 0;
        for (int k = 0; k < na && ok; k++) if (blk[succ[k][s]] != blk[succ[k][t]]) ok = 0;
    }
    for (uint32_t c = 0; c < ncl && ok; c++) if (rep[c] == UINT32_MAX) ok = 0;
    char pdgst[65]; dc_sha256_hex((const char *)blk, (size_t)n * sizeof *blk, pdgst);
    Sx *bits = dc_form("Cone", NULL); for (int j = 0; j < K; j++) sx_push(bits, dc_int(pv[j]));
    CQ_FREE();
    sym_res_words = (int)ncl; sym_res_nodes = nodes;
    if (failed) { sx_free(bits); dc_bdd_free(bm); return dc_unsupported(m, "%s: BDD node limit reached", h); }
    if (!ok) { sx_free(bits); dc_bdd_free(bm); return dc_unsupported(m, "%s: internal check failed (cone quotient not stable)", h); }
    Sx *val = dc_form("Value", dc_form("Refinement", dc_form("Representation", dc_sym(slot >= 0 ? m->der[slot].name : "?"), NULL),
                      dc_form("Classes", u64sym(ncl), NULL), dc_form("Rounds", u64sym(rounds), NULL),
                      dc_form("ConeConfigurations", u64sym(n), NULL), R ? dc_form("ReachableConeConfigurations", u64sym(nreach), NULL) : NULL, NULL), NULL);
    Sx *ev = dc_form("Evidence", dc_form("Certificate", dc_form("Kind", dc_sym("ConeEnumeration"), NULL), bits,
                     dc_form("ActingActions", dc_int(na), dc_int(M->nact), NULL), dc_form("PartitionSha256", sx_str(pdgst), NULL),
                     dc_form("SelfCheck", dc_sym("Stable"), NULL), NULL), NULL);
    /* proofs: the cone is an exact projection for M (and preserved by the reach machine when its actions differ) */
    int same = R && R->nact == M->nact; for (int a = 0; same && a < M->nact; a++) if (R->act[a].map != M->act[a].map) same = 0;
    int pr = -1; char pdg[65] = "", why2[160] = "proof not attempted";
    for (int pass = 0; pass < (R && !same ? 2 : 1); pass++) {
        Cnf cn; int goal; memset(&cn, 0, sizeof cn);
        if (sym_cnf_induce(&cn, S, pass ? R : M, pv, K, 1, !pass, &goal) == 0) pr = sym_prove(&cn, goal, pdg, why2, sizeof why2); else { pr = -1; snprintf(why2, sizeof why2, "CNF generation failed"); }
        cnf_free(&cn);
        if (pr == 0) { dc_bdd_free(bm); sx_free(val); sx_free(ev); return dc_unsupported(m, "%s: decision diagrams and SAT solver disagree on the cone (%s)", h, why2); }
        if (pr != 1) break;
        sx_push(ev->items[1], sym_proof_form(pdg));
    }
    dc_bdd_free(bm);
    DcScope sc = { "M3-SymbolicBitVector", -1, "", NULL };
    Sx *subj = dc_form("Subject", dc_form("Machine", dc_sym(M->name), NULL), NULL), *claim = dc_form("Claim", sx_copy(q), NULL);
    if (pr == 1) return dc_envelope_scoped(m, VERDICT_HOLDS, 1, claim, subj, val, ev, NULL, &sc);
    char buf[512], dg[65]; int bl = snprintf(buf, sizeof buf, "%s|%s|%s|%s", m->digest, h, M->name, pdgst); dc_sha256_hex(buf, (size_t)bl, dg);
    char rs[256]; snprintf(rs, sizeof rs, "decision-diagram answer; obligations not yet replayed by a checked proof (%s)", why2);
    Sx *res = dc_envelope_scoped(m, VERDICT_HOLDS, 1, claim, subj, val, ev, rs, &sc);
    sym_set_conditional(res, dg); return res;
}

Sx *dc_req_sym(DcRun *r, const Sx *q, const char *head, int slot) {
    char err[256]; SymMod S;
    sym_res_words = -1; sym_res_nodes = 0; sym_res_xcheck = 0;
    sym_nat = r->m->natarith;
    int rrc = sym_read(r->m->source, &S, err, sizeof err);
    if (rrc == -2) { char ub[160]; return dc_unsupported(r->m, "symbolic module: form outside the symbolic backend fragment (libraries: %s): %s", dc_module_uses(r->m->source, ub, sizeof ub), err); }
    if (rrc) return dc_invalid(r->m, "symbolic module: %s", err);
    if (sym_nat) { char tw[256]; if (nat_twin_check(&S, tw, sizeof tw)) return dc_unsupported(r->m, "symbolic module: NatArith twin self-check failed: %s", tw); }
    if (!strcmp(head, "CheckBlockPartition")) return sym_policy(sym_req_partition(r->m, &S, q));
    if (!strcmp(head, "ClockRates") && r->m->discovery) return sym_req_clock_rates(r, &S, q);   /* M7 opt-in (F07) */
    if (!strcmp(head, "MinimizeForQueries")) return sym_policy(sym_req_minimize(r, &S, q, slot));
    if ((!strcmp(head, "InduceExact") || !strcmp(head, "Defects")) && dc_eval_beyond_release()) return sym_policy(sym_req_proj(r, &S, q, head, slot, NULL));   /* T-SYM: projection encodings */
    if (!strcmp(head, "CheckNow") || !strcmp(head, "CheckBehavioral") || !strcmp(head, "MeasureBehavioral")) return sym_policy(sym_req_repr(r, &S, q, head));
    return dc_unsupported(r->m, "request %s: not implemented by the symbolic engine (it answers CheckBlockPartition, MinimizeForQueries, CheckNow, CheckBehavioral, MeasureBehavioral, and ClockRates under Use Discovery; see docs/M7-BLOCKED.md; module read: %d carriers, %d maps, %d machines)", head, S.ncar, S.nmap, S.nmach);
}

/* ---- transport rules (spec Table 7, remove queries or actions) ----
 * Checked upper bounds stand; a witness stands only if its labels avoid the removed one;
 * "coarsest" does not transport and becomes "sufficient"; anything else is recomputed. */
typedef enum { SYM_TR_STANDS, SYM_TR_SUFFICIENT, SYM_TR_RECOMPUTE, SYM_TR_DROPPED } SymTr;
__attribute__((unused)) static SymTr sym_transport_remove(const char *kind, const Sx *labels, const char *removed) {
    if (!strcmp(kind, "UpperBound")) return SYM_TR_STANDS;
    if (!strcmp(kind, "Coarsest")) return SYM_TR_SUFFICIENT;
    if (!strcmp(kind, "Witness")) {
        if (labels && labels->kind == SX_LIST)
            for (size_t i = 1; i < labels->n; i++) if (sx_is_sym(labels->items[i], removed)) return SYM_TR_DROPPED;
        return SYM_TR_STANDS;
    }
    return SYM_TR_RECOMPUTE;
}

/* ---- T-EX1-WEAKEST (beyond release only, docs/WEAKEST_GREEDY_RADIUS.md): minimum dominating set ----
 * Centers are variables 1..n; per state x a clause of the centers within the bound of x (wi[x*n+c]);
 * "at most k centers" is the sequential-counter (Sinz) encoding. */
static int cover_cnf(Cnf *c, int n, const unsigned char *wi, int k) {
    if (cnf_init(c, n)) return -1;
    for (int x = 0; x < n; x++) { for (int y = 0; y < n; y++) if (wi[x * n + y]) cnf_lit(c, y + 1); cnf_lit(c, 0); c->ncl++; }
    if (k <= 0) { for (int i = 1; i <= n; i++) cnf_add(c, -i, 0, 0); return c->bad ? -1 : 0; }
    if (k >= n) return c->bad ? -1 : 0;
    int base = c->nv; c->nv += (n - 1) * k;
#define SV(i, j) (base + ((i) - 1) * k + (j))   /* s_{i,j}, i = 1..n-1, j = 1..k */
    cnf_add(c, -1, SV(1, 1), 0);
    for (int j = 2; j <= k; j++) cnf_add(c, -SV(1, j), 0, 0);
    for (int i = 2; i < n; i++) {
        cnf_add(c, -i, SV(i, 1), 0); cnf_add(c, -SV(i - 1, 1), SV(i, 1), 0);
        for (int j = 2; j <= k; j++) { cnf_add(c, -i, -SV(i - 1, j - 1), SV(i, j)); cnf_add(c, -SV(i - 1, j), SV(i, j), 0); }
        cnf_add(c, -i, -SV(i - 1, k), 0);
    }
    cnf_add(c, -n, -SV(n - 1, k), 0);
#undef SV
    return c->bad ? -1 : 0;
}
/* 1: a model with at most k centers, written to cen and got; 0: unsatisfiable; -1: failure (why). */
static int cover_solve(Cnf *c, int n, int *cen, int *got, char *why, size_t ws) {
    const char *cad = penv("DCALC_CADICAL"), *dir = penv("DCALC_PROOF_DIR");
    char d[512], cf[600], of[600]; int rc = -1;
    snprintf(d, sizeof d, "%s/dcalc-cover-XXXXXX", dir ? dir : "/tmp");
    if (!mkdtemp(d)) { snprintf(why, ws, "cannot create a solver directory"); return -1; }
    snprintf(cf, sizeof cf, "%s/cover.cnf", d); snprintf(of, sizeof of, "%s/solve.out", d);
    FILE *f = fopen(cf, "w");
    if (!f) { snprintf(why, ws, "cannot write the CNF"); goto done; }
    fprintf(f, "p cnf %d %zu\n", c->nv, c->ncl);
    for (size_t i = 0; i < c->n; i++) { if (c->cl[i]) fprintf(f, "%d ", c->cl[i]); else fputs("0\n", f); }
    if (fclose(f)) { snprintf(why, ws, "cannot write the CNF"); goto done; }
    {
        char *av[] = { (char *)cad, "-q", cf, NULL };
        int r = sym_run(av, of);
        if (r == 20) { rc = 0; goto done; }
        if (r != 10) { snprintf(why, ws, "solver exit %d", r); goto done; }
        FILE *o = fopen(of, "r"); char ln[8192]; *got = 0;
        if (!o) { snprintf(why, ws, "cannot read the solver model"); goto done; }
        while (fgets(ln, sizeof ln, o)) {
            if (ln[0] != 'v') continue;
            for (char *p = ln + 1, *e; ; p = e) { long l = strtol(p, &e, 10); if (e == p) break; if (l > 0 && l <= n) cen[(*got)++] = (int)l - 1; }
        }
        fclose(o); rc = 1;
    }
done:
    if (!penv("DCALC_PROOF_KEEP")) { unlink(cf); unlink(of); rmdir(d); }
    return rc;
}
int dc_sym_min_cover(int n, const unsigned char *wi, int *cen, int *k, char *dg, int *nv, size_t *ncl, char *why, size_t ws) {
    for (;;) {
        Cnf c; int t[256], got = 0, r;
        if (*k <= 0) { snprintf(why, ws, "no lower bound: zero centers"); return -1; }
        if (cover_cnf(&c, n, wi, *k - 1)) { cnf_free(&c); snprintf(why, ws, "out of memory building the CNF"); return -1; }
        r = cover_solve(&c, n, t, &got, why, ws);
        if (r < 0) { cnf_free(&c); return -1; }
        if (r == 1) {   /* structural check: the model is at most k-1 centers covering every state */
            int ok = got <= *k - 1;
            for (int x = 0; x < n && ok; x++) { int hit = 0; for (int j = 0; j < got; j++) if (wi[x * n + t[j]]) hit = 1; ok = hit; }
            cnf_free(&c);
            if (!ok) { snprintf(why, ws, "solver model fails the cover check"); return -1; }
            memcpy(cen, t, (size_t)got * sizeof *t); *k = got; continue;
        }
        r = sym_prove(&c, c.tru, dg, why, ws); *nv = c.nv; *ncl = c.ncl; cnf_free(&c);
        if (r == 1) return 1;
        if (r == 0) snprintf(why, ws, "solver disagrees with itself on %d centers", *k - 1);
        return -1;
    }
}
Sx *dc_sym_cover_proof_form(const char *dg) { return sym_proof_form(dg); }
int dc_sym_backend_ready(char *why, size_t ws) {
    const char *cad = penv("DCALC_CADICAL"), *cake = penv("DCALC_CAKE_LPR"), *dir = penv("DCALC_PROOF_DIR");
    if (!cad || !cake) { snprintf(why, ws, "no proof backend configured (DCALC_CADICAL, DCALC_CAKE_LPR)"); return 0; }
    char d[512]; snprintf(d, sizeof d, "%s/dcalc-proof-XXXXXX", dir ? dir : "/tmp");
    if (!mkdtemp(d)) { snprintf(why, ws, "cannot create a proof directory"); return 0; }
    int ok = sym_backend_ok(cad, cake, d); rmdir(d);
    if (!ok) snprintf(why, ws, "%.150s", sym_be_why);
    return ok;
}

/* ---- T-EX1-FEWEST (beyond release only, docs/WEAKEST_CODES.md): fewest codes as a graph coloring ----
 * Variable v*k+j+1 says state v gets code j.  Per state a clause "some code", per conflicting pair and code a
 * clause "not both", and units giving the states of the clique the first codes (doc03 l.873-877). */
static int color_cnf(Cnf *c, int n, const unsigned char *cf, const int *clq, int nc, int k) {
    if (cnf_init(c, n * k)) return -1;
    for (int v = 0; v < n; v++) { for (int j = 0; j < k; j++) cnf_lit(c, v * k + j + 1); cnf_lit(c, 0); c->ncl++; }
    for (int x = 0; x < n; x++) for (int y = x + 1; y < n; y++) if (cf[x * n + y])
        for (int j = 0; j < k; j++) cnf_add(c, -(x * k + j + 1), -(y * k + j + 1), 0);
    for (int j = 0; j < nc && j < k; j++) cnf_add(c, clq[j] * k + j + 1, 0, 0);
    return c->bad ? -1 : 0;
}
/* 1: a coloring with at most k codes in col (structurally checked); 0: unsatisfiable; -1: failure (why). */
int dc_sym_color_model(int n, const unsigned char *cf, const int *clq, int nc, int k, int *col, char *dg, int *nv, size_t *ncl, char *why, size_t ws) {
    const char *cad = penv("DCALC_CADICAL"), *dir = penv("DCALC_PROOF_DIR");
    if (!cad) { snprintf(why, ws, "no proof backend configured (DCALC_CADICAL, DCALC_CAKE_LPR)"); return -1; }
    Cnf c; if (color_cnf(&c, n, cf, clq, nc, k)) { cnf_free(&c); snprintf(why, ws, "out of memory building the CNF"); return -1; }
    char d[512], cfn[600], of[600]; int rc = -1;
    snprintf(d, sizeof d, "%s/dcalc-color-XXXXXX", dir ? dir : "/tmp");
    if (!mkdtemp(d)) { cnf_free(&c); snprintf(why, ws, "cannot create a solver directory"); return -1; }
    snprintf(cfn, sizeof cfn, "%s/color.cnf", d); snprintf(of, sizeof of, "%s/solve.out", d);
    FILE *f = fopen(cfn, "w");
    if (!f) { snprintf(why, ws, "cannot write the CNF"); goto done; }
    fprintf(f, "p cnf %d %zu\n", c.nv, c.ncl);
    for (size_t i = 0; i < c.n; i++) { if (c.cl[i]) fprintf(f, "%d ", c.cl[i]); else fputs("0\n", f); }
    if (fclose(f)) { snprintf(why, ws, "cannot write the CNF"); goto done; }
    {
        char *av[] = { (char *)cad, "-q", cfn, NULL };
        int r = sym_run(av, of);
        if (r == 20) { *nv = c.nv; *ncl = c.ncl; if (file_sha(cfn, dg)) snprintf(why, ws, "cannot hash the CNF"); else rc = 0; goto done; }
        if (r != 10) { snprintf(why, ws, "solver exit %d", r); goto done; }
        FILE *o = fopen(of, "r"); char ln[8192];
        if (!o) { snprintf(why, ws, "cannot read the solver model"); goto done; }
        for (int v = 0; v < n; v++) col[v] = -1;
        while (fgets(ln, sizeof ln, o)) {
            if (ln[0] != 'v') continue;
            for (char *p = ln + 1, *e; ; p = e) { long l = strtol(p, &e, 10); if (e == p) break;
                if (l > 0 && l <= (long)n * k && col[(l - 1) / k] < 0) col[(l - 1) / k] = (int)((l - 1) % k); }
        }
        fclose(o);
        int ok = 1;   /* structural check: every state has a code and no conflicting pair shares one */
        for (int v = 0; v < n && ok; v++) if (col[v] < 0) ok = 0;
        for (int x = 0; x < n && ok; x++) for (int y = x + 1; y < n && ok; y++) if (cf[x * n + y] && col[x] == col[y]) ok = 0;
        if (!ok) { snprintf(why, ws, "solver model fails the coloring check"); goto done; }
        rc = 1;
    }
done:
    cnf_free(&c);
    if (!penv("DCALC_PROOF_KEEP")) { unlink(cfn); unlink(of); rmdir(d); }
    return rc;
}
/* 1: no coloring with k codes, the refutation replayed by cake_lpr (dg = CNF sha256, nv/ncl its size);
 * 0: satisfiable; -1: failure (why). */
/* 1 when no checker is configured but the solver is the pinned one (version and DCALC_CADICAL_SHA256): its
 * "unsatisfiable" may then support a Conditional answer (doc03 l.1106-1107).  A checker that is configured but
 * unpinned, different or failing is not this case. */
int dc_sym_solver_only(void) {
    const char *cad = penv("DCALC_CADICAL"), *ps = penv("DCALC_CADICAL_SHA256"), *dir = penv("DCALC_PROOF_DIR");
    if (!cad || !ps || penv("DCALC_CAKE_LPR")) return 0;
    char sha[65], d[512], vf[600], buf[256] = {0};
    if (file_sha(cad, sha) || strcmp(ps, sha)) return 0;
    snprintf(d, sizeof d, "%s/dcalc-color-XXXXXX", dir ? dir : "/tmp"); if (!mkdtemp(d)) return 0;
    snprintf(vf, sizeof vf, "%s/version.out", d);
    char *av[] = { (char *)cad, "--version", NULL }; int r = sym_run(av, vf);
    FILE *f = fopen(vf, "rb"); if (f) { size_t k = fread(buf, 1, sizeof buf - 1, f); buf[k] = 0; fclose(f); }
    unlink(vf); rmdir(d);
    return r == 0 && !strncmp(buf, "3.0.1", 5) && (!buf[5] || buf[5] == '\n' || buf[5] == ' ');
}
/* The answer rests on the solver's unreplayed "unsatisfiable" for the CNF with sha256 dg.  0 when done. */
int dc_sym_solver_conditional(Sx *res, const char *dg) {
    Sx *st = sx_find(res, "Status", 1), *as = sx_find(res, "Assumptions", 1), *au = sx_find(res, "Assurance", 1);
    Sx *g = au ? sx_find(au, "Ground", 1) : NULL, *rp = au ? sx_find(au, "Replayed", 1) : NULL;
    if (!st || st->n != 2 || !as || !g || g->n != 2 || !rp || rp->n != 2) return -1;
    sx_free(st->items[1]); st->items[1] = dc_sym("Conditional");
    sx_free(g->items[1]); g->items[1] = dc_sym("TrustedBackend");
    sx_free(rp->items[1]); rp->items[1] = dc_sym("False");
    sx_push(as, dc_form("TrustedBackend", dc_sym("cadical"), dc_sym("3.0.1"), dc_sym("SAT"), sx_str(dg), NULL));
    return 0;
}
int dc_sym_color_refute(int n, const unsigned char *cf, const int *clq, int nc, int k, char *dg, int *nv, size_t *ncl, char *why, size_t ws) {
    Cnf c; if (color_cnf(&c, n, cf, clq, nc, k)) { cnf_free(&c); snprintf(why, ws, "out of memory building the CNF"); return -1; }
    int r = sym_prove(&c, c.tru, dg, why, ws); *nv = c.nv; *ncl = c.ncl; cnf_free(&c);
    return r;
}
