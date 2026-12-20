/* M0 requests, part 2: InduceExact (quotient machine + abstraction arrow). */
#include "ops_internal.h"
#include "obligations.h"
#include "ops_run.h"
#include "api.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* Build the quotient view of representation ri: states are the codes in the
 * image of the encoding; observations and actions are read through any
 * preimage (well defined because the obligations hold). */
static void quotient_view(const DcModule *m, int ri, const char *id, DcView *v) {
    const DcRepr *r = &m->rep[ri]; const DcMachine *mc = &m->mach[r->machine];
    const DcMap *enc = &m->map[r->encode];
    size_t ns = m->car[mc->states].n, nc = m->car[enc->to].n;
    memset(v, 0, sizeof *v);
    snprintf(v->id, sizeof v->id, "%s", id);
    v->states = enc->to; v->n = nc;
    v->valid = calloc(nc ? nc : 1, sizeof(int));
    int *pre = malloc((nc ? nc : 1) * sizeof(int));
    for (size_t c = 0; c < nc; c++) pre[c] = -1;
    for (size_t s = 0; s < ns; s++) if (pre[enc->table[s]] < 0) { pre[enc->table[s]] = (int)s; v->valid[enc->table[s]] = 1; }
    v->nobs = mc->nobs; v->nact = mc->nact;
    for (size_t k = 0; k < mc->nobs; k++) {
        snprintf(v->obs_label[k], DC_MAX_NAME, "%s", mc->obs[k].label);
        v->obs_car[k] = m->map[mc->obs[k].map].to;
        v->obs_tol[k] = mc->obs[k].tol;
        v->obs[k] = calloc(nc ? nc : 1, sizeof(int));
        for (size_t c = 0; c < nc; c++) if (pre[c] >= 0) v->obs[k][c] = m->map[mc->obs[k].map].table[pre[c]];
    }
    for (size_t k = 0; k < mc->nact; k++) {
        snprintf(v->act_label[k], DC_MAX_NAME, "%s", mc->act[k].label);
        v->act[k] = calloc(nc ? nc : 1, sizeof(int));
        for (size_t c = 0; c < nc; c++) if (pre[c] >= 0) v->act[k][c] = enc->table[m->map[mc->act[k].map].table[pre[c]]];
    }
    free(pre);
}

/* M7 opt-in (Use Hyperseed, M01): (InduceExact (Output D Representation)) where D is a Checked Refine.  The
 * refined partition is re-checked here (every state in exactly one block, actions block-to-block) and the
 * quotient is reported as an ExactAbstraction with one state per block. */
static Sx *induce_exact_output(DcRun *r, const Sx *q) {
    DcModule *m = r->m; const Sx *o = q->items[1];
    if (q->n != 2 || o->n != 3 || o->items[1]->kind != SX_SYM || !sx_is_sym(o->items[2], "Representation"))
        return dc_invalid(m, "InduceExact: expected (InduceExact (Output D Representation))");
    int d = dc_find_derive(m, o->items[1]->text);
    if (d < 0) return dc_invalid(m, "InduceExact: names no declared Derive (%s)", o->items[1]->text);
    const Sx *pr = dc_run_derive(r, d);
    if (!pr) return dc_invalid(m, "InduceExact: Derive %s: cyclic reference", o->items[1]->text);
    DcStatus st = dc_result_status(pr);
    if (st == DC_UNSUPPORTED) return dc_unsupported(m, "InduceExact: premise Derive %s is Unsupported", o->items[1]->text);
    if (st != DC_CHECKED) return dc_invalid(m, "InduceExact: Output projects only from Checked results (Derive %s is %s)", o->items[1]->text, dc_status_name(st));
    const Sx *val = sx_find(pr, "Value", 1), *rf = val && val->n == 2 ? val->items[1] : NULL;
    const Sx *part = rf && sx_head_is(rf, "Refinement") ? sx_find(rf, "Partition", 1) : NULL;
    const Sx *rn = rf ? sx_find(rf, "Representation", 1) : NULL;
    if (!part || !rn || rn->n != 2) return dc_invalid(m, "InduceExact: Derive %s has no Representation output", o->items[1]->text);
    const Sx *subj = sx_find(sx_find(pr, "Binding", 1), "Subject", 1);
    const Sx *mrow = subj ? sx_find(subj, "Machine", 1) : NULL;
    int mi = -1;
    for (size_t i = 0; mrow && mrow->n == 2 && i < m->nmach; i++) if (sx_is_sym(mrow->items[1], m->mach[i].name)) mi = (int)i;
    if (mi < 0) return dc_invalid(m, "InduceExact: Derive %s binds no admitted machine", o->items[1]->text);
    const DcMachine *mc = &m->mach[mi]; const DcCarrier *S = &m->car[mc->states]; size_t n = S->n;
    int *cls = malloc((n ? n : 1) * sizeof *cls); for (size_t i = 0; i < n; i++) cls[i] = -1;
    int ok = 1; size_t nb = 0;
    for (size_t b = 1; b < part->n && ok; b++) {
        const Sx *B = part->items[b];
        if (!sx_head_is(B, "Block") || B->n < 2) { ok = 0; break; }
        for (size_t k = 1; k < B->n; k++) { int s = dc_carrier_index(S, B->items[k]); if (s < 0 || cls[s] >= 0) { ok = 0; break; } cls[s] = (int)nb; }
        nb++;
    }
    for (size_t i = 0; i < n && ok; i++) if (cls[i] < 0) ok = 0;
    if (!ok) { free(cls); return dc_invalid(m, "InduceExact: the Representation output of %s is not a partition of %s", o->items[1]->text, S->name); }
    /* canonical update witness (T-RESIDUE, doc03 ex1lib.update_witness): the least same-block pair in carrier
     * order, then the first action in declaration order whose successors fall in different blocks */
    int cong = 1; size_t ws = 0, wt = 0, wp = 0;
    for (size_t s = 0; s < n && cong; s++) for (size_t t = s + 1; t < n && cong; t++) {
        if (cls[s] != cls[t]) continue;
        for (size_t p = 0; p < mc->nact && cong; p++) { const int *a = m->map[mc->act[p].map].table;
            if (cls[a[s]] != cls[a[t]]) { cong = 0; ws = s; wt = t; wp = p; } } }
    free(cls);
    Sx *subject = dc_form("Subject", dc_form("Representation", dc_sym(rn->items[1]->text), NULL), dc_form("Machine", dc_sym(mc->name), NULL), NULL);
    if (!cong) {
        /* reachable only from a staged partition, (Until (Steps k)) (beyond release): a Refine Until Stable result is
         * closed under the actions by construction.  The staged partition is not a machine (doc03 ex1, Staged2Machine): Refuted. */
        const int *a = m->map[mc->act[wp].map].table;
        Sx *w = dc_form("UpdateWitness", dc_form("Pair", sx_copy(S->elems[ws]), sx_copy(S->elems[wt]), NULL),
                        dc_form("Do", dc_sym(mc->act[wp].label), NULL),
                        dc_form("Results", sx_copy(S->elems[a[ws]]), sx_copy(S->elems[a[wt]]), NULL), NULL);
        return dc_envelope(m, VERDICT_FAILS, 1, dc_claim_of(q, "Literal"), subject,
            dc_form("Value", dc_form("Refutation", dc_form("Obligation", dc_sym(dc_obl_name(OBL_UPDATE)), NULL), NULL), NULL),
            dc_form("Evidence", dc_form("Witness", w, NULL), NULL), NULL);
    }
    Sx *cert = dc_form("Certificate", dc_form("Kind", dc_sym("rule"), NULL), dc_form("Rule", dc_sym("RefinedQuotient"), NULL), sx_copy(part), NULL);
    return dc_envelope(m, VERDICT_HOLDS, 1, dc_claim_of(q, "Literal"), subject,
        dc_form("Value", dc_form("ExactAbstraction", dc_form("Defect", dc_form("Interval", dc_int(0), dc_int(0), NULL), NULL),
                 dc_form("Machine", dc_sym(mc->name), NULL), dc_form("States", dc_int((long)nb), NULL),
                 dc_form("Representation", dc_sym(rn->items[1]->text), NULL), NULL), NULL),
        dc_form("Evidence", cert, NULL), NULL);
}
Sx *dc_req_induce_exact(DcRun *r, const Sx *q, int slot) {
    DcModule *m = r->m;
    /* T-SMALL (ours): the (Output D Representation) form is evaluated on every module in beyond-release mode,
     * not only on a (Use Hyperseed) module; release mode keeps the lowering refusal below. */
    if ((m->hyperseed || dc_eval_beyond_release()) && q->n >= 2 && sx_head_is(q->items[1], "Output")) return induce_exact_output(r, q);
    if (q->n >= 2 && sx_head_is(q->items[1], "Output") && q->items[1]->n == 3 && q->items[1]->items[1]->kind == SX_SYM && sx_is_sym(q->items[1]->items[2], "Representation"))
        return dc_unsupported(m, "InduceExact: the (Output D Representation) form is evaluated only on a (Use Hyperseed) module (M7); libraries: Core");   /* lowering-unsupported */
    if (q->n < 2 || q->items[1]->kind != SX_SYM) return dc_invalid(m, "InduceExact: field Representation missing or not a name");
    const char *nm = q->items[1]->text; int ri = dc_find_repr(m, nm);
    if (ri < 0) {
        if (dc_declared_unsupported(m, nm)) return dc_skip_why(m, nm)[0] ? dc_unsupported(m, "InduceExact: Representation %s is outside the M0 fragment: %s", nm, dc_skip_why(m, nm))
                                                                          : dc_unsupported(m, "InduceExact: Representation %s is outside the M0 fragment", nm);
        return dc_invalid(m, "InduceExact: field Representation names no declared representation (%s)", nm);
    }
    if (m->mach[m->rep[ri].machine].graded_obs || m->mach[m->rep[ri].machine].nmerge || (m->rep[ri].tol >= 0 && m->tol[m->rep[ri].tol].kind != DC_TOL_TRIVIAL))
        return dc_req_induce_graded(r, q, slot);
    if (q->n != 2) return dc_invalid(m, "InduceExact: field 2 is unexpected; InduceExact takes one Representation");
    const DcRepr *rp = &m->rep[ri];
    Sx *subject = dc_form("Subject", dc_form("Representation", dc_sym(rp->name), NULL),
                          dc_form("Machine", dc_sym(m->mach[rp->machine].name), NULL), NULL);
    /* Boundary 3: obligations come from the admitted IR and carry its digest. */
    DcObligationRec ob[3]; size_t nk = dc_obligations_emit(m, ri, ob);
    DcOblKind ks[3]; for (size_t i = 0; i < nk; i++) ks[i] = ob[i].kind;
    Sx *checked = dc_form("Obligations", NULL);
    for (size_t i = 0; i < nk; i++) {
        Sx *w = NULL;
        if (!dc_obligation(m, ri, ks[i], &w)) {
            int rep = dc_obligation_replay(m, ri, ks[i], w);
            sx_free(checked);
            return dc_envelope(m, VERDICT_FAILS, rep, dc_claim_of(q, "Literal"), subject,
                dc_form("Value", dc_form("Refutation", dc_form("Obligation", dc_sym(dc_obl_name(ks[i])), NULL), NULL), NULL),
                dc_form("Evidence", dc_obligation_form(m, &ob[i]), dc_form("Witness", w, NULL), NULL), NULL);
        }
        sx_push(checked, dc_obligation_form(m, &ob[i]));
    }
    /* All obligations hold: the quotient exists.  Certificate = the code
     * classes (literal), replayed independently of the search above. */
    const DcMachine *mc = &m->mach[rp->machine]; const DcCarrier *S = &m->car[mc->states];
    const DcMap *enc = &m->map[rp->encode]; const DcCarrier *C = &m->car[enc->to];
    Sx *fib = dc_form("Fibers", NULL);
    for (size_t c = 0; c < C->n; c++) {
        Sx *b = NULL;
        for (size_t s = 0; s < S->n; s++) if (enc->table[s] == (int)c) {
            if (!b) b = dc_form("Fiber", sx_copy(C->elems[c]), NULL);
            sx_push(b, sx_copy(S->elems[s]));
        }
        if (b) sx_push(fib, b);
    }
    /* replay: every state in exactly one fiber, fiber code = encode(state),
     * obs constant and actions fiber-to-fiber inside each fiber */
    int ok = 1; size_t seen = 0;
    for (size_t b = 1; b < fib->n && ok; b++) {
        const Sx *F = fib->items[b]; int c = dc_carrier_index(C, F->items[1]); int s0 = -1;
        for (size_t k = 2; k < F->n && ok; k++) {
            int s = dc_carrier_index(S, F->items[k]);
            if (s < 0 || c < 0 || enc->table[s] != c) { ok = 0; break; }
            seen++;
            if (s0 < 0) { s0 = s; continue; }
            for (size_t p = 0; p < mc->nobs; p++) if (m->map[mc->obs[p].map].table[s] != m->map[mc->obs[p].map].table[s0]) ok = 0;
            for (size_t p = 0; p < mc->nact; p++) { const int *a = m->map[mc->act[p].map].table; if (enc->table[a[s]] != enc->table[a[s0]]) ok = 0; }
        }
    }
    if (seen != S->n) ok = 0;
    char id[160] = "(Output ? Machine)";
    if (slot >= 0) {
        snprintf(id, sizeof id, "(Output %s Machine)", m->der[slot].name);
        r->has_view[slot] = 1; quotient_view(m, ri, id, &r->view[slot]);
        DcArrow *A = &r->arrow[slot]; r->arrow_kind[slot] = 1;
        A->src = rp->machine; A->tgt = -1; A->src_car = mc->states; A->tgt_car = enc->to;
        A->table = malloc((S->n ? S->n : 1) * sizeof(int)); memcpy(A->table, enc->table, S->n * sizeof(int));
        A->surjective = 1;
        A->src_valid = NULL;   /* review 4 F6: every machine state is a source state */
        A->tgt_valid = malloc((enc->to < 0 ? 1 : (m->car[enc->to].n ? m->car[enc->to].n : 1)) * sizeof(int));
        for (size_t c = 0; c < m->car[enc->to].n; c++) A->tgt_valid[c] = r->view[slot].valid[c];
        snprintf(A->src_id, sizeof A->src_id, "%s", mc->name); snprintf(A->tgt_id, sizeof A->tgt_id, "%s", id);
    }
    size_t nblocks = fib->n - 1;
    Sx *cert = dc_form("Certificate", dc_form("Kind", dc_sym("Prefixpoint"), NULL), dc_form("Checks", sx_copy(checked), NULL), fib, NULL);
    sx_free(checked);
    return dc_envelope(m, VERDICT_HOLDS, ok, dc_claim_of(q, "Literal"), subject,
        dc_form("Value", dc_form("ExactAbstraction", dc_form("Defect", dc_form("Interval", dc_int(0), dc_int(0), NULL), NULL),
                 dc_form("Machine", dc_sym(id), NULL), dc_form("States", dc_int((long)nblocks), NULL),
                 dc_form("Encode", dc_sym(enc->name), NULL), NULL), NULL),
        dc_form("Evidence", cert, NULL), NULL);
}
