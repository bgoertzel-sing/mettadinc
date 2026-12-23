/* Internal interfaces shared by the M0 request implementations. */
#ifndef DCALC_OPS_INTERNAL_H
#define DCALC_OPS_INTERNAL_H
#include "ops.h"

typedef enum { VERDICT_HOLDS, VERDICT_FAILS, VERDICT_UNSUPPORTED, VERDICT_INVALID } DcVerdict;

/* The one assurance policy: verdict + whether the evidence replayed -> status. */
DcStatus dc_assure(DcVerdict v, int evidence_replays);

/* A machine view: a declared machine, or a derived quotient machine whose
 * states are the image of an encoding inside the code carrier. */
#define DC_MAX_PORTS 16
typedef struct {
    char id[160];              /* interface identity, e.g. "Concrete" or "(Output AB Machine)" */
    int states;                /* carrier index of the state set */
    size_t n;                  /* carrier size */
    int *valid;                /* valid[i]: state i is a state of this view */
    size_t nobs, nact;
    char obs_label[DC_MAX_PORTS][DC_MAX_NAME];
    int obs_car[DC_MAX_PORTS];
    int *obs[DC_MAX_PORTS];    /* obs[k][i] index in obs_car[k] (valid i only) */
    char act_label[DC_MAX_PORTS][DC_MAX_NAME];
    int *act[DC_MAX_PORTS];    /* act[k][i] state index (valid i only) */
    int obs_tol[DC_MAX_PORTS]; /* M2: value tolerance of observation k, -1 literal */
} DcView;

/* T-M2-LARGE (ours, beyond release): the state cap of the M2 table engine for graded
 * representation claims (Defects / Check* on a Representation) and MinimizeForQueries.
 * Release keeps 256 (the engine as released); --beyond-release admits up to
 * DC_M2_BEYOND_MAX_STATES states (n x n tables of 16-byte rationals: 1024 states = 16 MiB
 * per table).  Above the cap the request stays Unsupported. */
#define DC_M2_RELEASE_MAX_STATES 256
#define DC_M2_BEYOND_MAX_STATES 1024
size_t dc_m2_state_cap(void);

void dc_view_of_machine(const DcModule *m, int mi, DcView *v);
void dc_view_copy(const DcView *a, DcView *b);
void dc_view_free(DcView *v);

/* Envelope builders (all statuses pass through dc_assure). */
Sx *dc_sym(const char *s);
Sx *dc_int(long v);
Sx *dc_form(const char *head, ...);   /* NULL-terminated children */
Sx *dc_envelope(const DcModule *m, DcVerdict v, int replays, Sx *claim, Sx *subject,
                Sx *value, Sx *evidence, const char *reason);
/* M2 scope of a graded claim: horizon -1 = Unbounded; discount "p/q" ("" = 1). */
typedef struct { const char *fragment; int horizon; char discount[32]; const char *policy; } DcScope;  /* policy NULL: PolicyClass None */
Sx *dc_envelope_scoped(const DcModule *m, DcVerdict v, int replays, Sx *claim, Sx *subject,
                Sx *value, Sx *evidence, const char *reason, const DcScope *sc);
Sx *dc_invalid(const DcModule *m, const char *fmt, ...);
Sx *dc_unsupported(const DcModule *m, const char *fmt, ...);
int dc_name_known_elsewhere(const Sx *src, const char *n);   /* lowering-unsupported */
const char *dc_module_uses(const Sx *src, char *buf, size_t n);
int dc_name_imported(const Sx *src, const char *n);
/* Boundary 2: union a premise's assumptions into a derived result (ops_core.c). */
void dc_result_add_premise(Sx *res, const Sx *premise, const char *premise_name);
/* Boundary 1: fill (Source ..) (Target ..) of a result binding (ops_core.c). */
void dc_result_bind_models(Sx *res, const char *src_id, const char *tgt_id);
#endif
