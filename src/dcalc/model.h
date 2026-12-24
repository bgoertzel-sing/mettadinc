/* Enumerated deterministic model for the MeTTaDinC M0 core.
 * A module is admitted from its DC.Module source: carriers are enumerated,
 * every map is tabulated over its source carrier, and every element is a
 * small integer index into its carrier.  Admission failures name the field. */
#ifndef DCALC_MODEL_H
#define DCALC_MODEL_H
#include "rat.h"
#include "sexp.h"

#define DC_MAX_NAME 64

typedef struct {
    char name[DC_MAX_NAME];
    size_t n;            /* number of elements */
    Sx **elems;          /* canonical value of each element */
    int value;           /* M2: synthesized carrier of a builtin value type (Rational01); grows during admission */
    int reach_parent;    /* M2: (Reach M (From e ...)): parent carrier + 1, 0 = none */
    int wide;            /* EX1-FORK (ours): more than DC_CAR_MAX elements; dc_find_carrier does not return it, dc_find_carrier_wide does */
    int *sub_idx;        /* M2: sub_idx[i] = index of element i in the parent carrier */
    int builtin_bool;    /* the Core builtin type Bool = {False, True}, made only for a (To Bool) map used as an
                            Observe port of a Crisp machine (t-2026-11-23-mettadinc-m0-bool-observe); never found by name */
    int image;           /* M0 type-form To: the values a (To type) map takes, named by the printed type; grows during admission */
    Sx *type;            /* image carriers: their element type (owned); NULL otherwise */
    int bvw;             /* T-BVTABLE (ours, beyond release): width n of a (BitVector n) (All) carrier; 0 otherwise */
} DcCarrier;
/* T-BVTABLE (ours): the table engine enumerates a (BitVector n) (All) carrier only for n <= this bound
 * (2^12 = 4096 elements, the bound of Product carriers); above it the carrier is refused, never truncated. */
#define DC_BV_TABLE_MAX_BITS 12
/* EX1-FORK (ours, beyond release, (Use Contracts) modules): a Product above DC_CAR_MAX elements is not tabled, but its
 * factors are recorded (DcBigProd) when it has at most DC_BIGPROD_MAX elements, so that a (Subset P p) can walk it
 * element by element.  The Subset may hold up to DC_WIDE_MAX elements; one above DC_CAR_MAX ("wide") may only be a
 * map's source, an Audit carrier or the On carrier of a Trivial/Discrete tolerance.  Above a bound: refused. */
#define DC_CAR_MAX 4096
#define DC_BIGPROD_MAX 262144   /* 2^18 */
#define DC_WIDE_MAX 16384       /* 2^14 */
typedef struct { char name[DC_MAX_NAME]; int k, idx[8]; size_t total; } DcBigProd;

typedef struct {
    char name[DC_MAX_NAME];
    int from, to;        /* carrier indices */
    int *table;          /* table[i] = index in carrier `to` */
} DcMap;

typedef struct { char label[DC_MAX_NAME]; int map; int tol; /* M2: (Values Tol) index, -1 literal */ } DcPort;

typedef struct {
    char name[DC_MAX_NAME];
    int states;          /* carrier index */
    DcPort obs[16];  size_t nobs;
    DcPort act[16];  size_t nact;
    int graded_obs;      /* an Observe carries (Values Tol): outside M0 */
    int bagged;          /* (Bag ...): nondeterministic, outside M0 */
    DcPort merge[4]; size_t nmerge;   /* M2: (Merge label map), map from (Product S S) to S */
} DcMachine;

/* Exact: codes compared literally (default). All: (Codes AllCodes), every code
 * accepted as equal, the tolerance that can hide a literal failure. */
typedef enum { DC_CODES_EXACT = 0, DC_CODES_ALL = 1 } DcCodes;

typedef struct {
    char name[DC_MAX_NAME];
    int machine;
    int encode;          /* map index */
    DcCodes codes;
    int tol;             /* tolerance index, -1 when exact */
} DcRepr;

typedef struct {
    char name[DC_MAX_NAME];
    Sx *source;          /* (Output X Machine) or a machine name */
    int target;          /* machine index */
    int map;
} DcAbsMap;

typedef struct { char name[DC_MAX_NAME]; Sx *request; } DcDerive;
/* M2: a finite law on a carrier; only the uniform law is admitted. */
typedef struct { char name[DC_MAX_NAME]; int on; int uniform; } DcMeas;

/* (Tolerance Name (On C) (Trivial)): identifies every pair of elements of C.
 * Other tolerance bodies are outside M0 and are noted as unsupported. */
/* M2 graded bodies: (Discrete), (OneMinusAbsoluteDifference) on rational
 * values, (SymmetricTable (Diagonal v) (a b (Rat p q)) ...) as a kernel. */
/* T-BVTABLE (ours, beyond release): (Meet t ...), doc03 s3.13 l.1174 "the pointwise minimum of tolerances", whose
 * components are (Pullback map tolerance) or tolerance names; held as the n*n table of distances (the maximum of the
 * component distances, the distance of the pointwise-minimum similarity). */
typedef enum { DC_TOL_TRIVIAL = 0, DC_TOL_DISCRETE, DC_TOL_ONE_MINUS_ABS, DC_TOL_SYM_TABLE, DC_TOL_MEET } DcTolKind;
typedef struct {
    char name[DC_MAX_NAME]; int on; int trivial;
    DcTolKind kind;
    DcRat *table;        /* SYM_TABLE: n*n kernel values, row-major; MEET: n*n distances, row-major; else NULL */
} DcTol;

typedef struct {
    char name[DC_MAX_NAME];
    char profile[DC_MAX_NAME];
    char digest[65];     /* sha256 of the canonical module text */
    Sx *source;          /* the admitted DC.Module form */
    Sx *raw_source;      /* Monitors: the module as written when Families elaborated it (NULL otherwise) */
    DcCarrier car[32];  size_t ncar;
    DcMap     map[64];  size_t nmap;
    DcMachine mach[16]; size_t nmach;
    DcRepr    rep[16];  size_t nrep;
    DcAbsMap  abs[16];  size_t nabs;
    DcDerive  der[32];  size_t nder;
    DcMeas    meas[16]; size_t nmeas;   /* M2: (Measure Name (On C) (Uniform)) */
    DcTol     tol[16];  size_t ntol;
    int unsupported_decls;   /* declarations outside the M0 fragment */
    int symbolic;            /* M3: (Carriers Symbolic); requests go to ops_sym.c, nothing tabulated */
    int stochastic;          /* M4 (opt-in only): Dynamics Stochastic; requests go to stoch.c, nothing tabulated */
    int snapshot;   /* M7 Z01 opt-in: (Carriers Snapshot) in beyond-release; read by ops_m7_snapshot.c */
    int natarith;   /* NatArith (opt-in only): (Use NatArith) in beyond-release; doc03 s3.13 */
    int ratarith;   /* WX-RATARITH: RationalArith (opt-in only, beyond release): exact Le/Lt/Min/Max on Rational and Int; doc05 s7.1 l.1996, Table l.2914 */
    int monitors;   /* Monitors (opt-in only): (Use Monitors) in beyond-release; doc03 s6.11, ops_mon.c */
    int hyperseed, neural, discovery, bitvectors, finitesets;   /* M7 (opt-in only): (Use X) in beyond-release; read by ops_m7.c */
    int transfers;           /* M6 (opt-in only): (Use Transfers) in beyond-release; MethodSystem/Transfer/Symmetry/TransferHive read by ops_transfers.c from m->source */
    int hives;               /* M6 (opt-in only): (Use Hives) in beyond-release; KernelHive/CrossKernel read by ops_hives.c from m->source */
    int contracts;           /* M6 (opt-in only): (Use Contracts) in beyond-release; Implementation decls read by ops_contracts.c from m->source */
    int nondet;              /* M5 (opt-in only): Dynamics Nondeterministic; requests go to ops_nondet.c, nothing tabulated */
    char basedir[512];       /* M4-estimates: directory Stream sources resolve against (set by dc_eval_request) */
    char profile_unsupported[2 * DC_MAX_NAME + 64];  /* non-empty: the whole module is outside M0 (reason) */
    char skipped[64][DC_MAX_NAME]; size_t nskip;  /* their names */
    char tmap[64][DC_MAX_NAME]; size_t ntmap;    /* M0 maps with a type form in From or To, tabulated per use carrier */
    char unsupported_first[2 * DC_MAX_NAME + 32];
    /* a reason naming the form for a skipped declaration (only set where a form-specific reason exists:
     * Bool Observe maps, type-form maps, Like machines and what uses them) */
    struct { char name[DC_MAX_NAME]; char why[256]; } skipwhy[32]; size_t nskipwhy;
    DcBigProd bigprod[8]; size_t nbigprod;   /* EX1-FORK: Products above DC_CAR_MAX, recorded, not tabled */
} DcModule;

/* Admission result: 0 ok; otherwise err names the field ("Map keep-ab: ..."). */
int dc_admit(const Sx *form, DcModule *m, char *err, size_t errsz);
void dc_module_free(DcModule *m);

int dc_find_carrier_wide(const DcModule *m, const char *name);   /* EX1-FORK: also finds wide carriers */
int dc_find_carrier(const DcModule *m, const char *name);
int dc_find_map(const DcModule *m, const char *name);
int dc_eval_body_map(const DcModule *m, const char *map, const Sx *arg, Sx **out, char *why, size_t wn);   /* WX-TRANSFER-2 */
int dc_eval_map_at(const DcModule *m, const char *map, const Sx *arg, Sx **out, char *why, size_t wn);    /* WX-TRANSFER-2 */
int dc_eval_map_at_logic(const DcModule *m, const char *map, const Sx *arg, Sx **out, char *why, size_t wn);   /* T-TABLE-SYMREQ */
int dc_eval_pred_at(const DcModule *m, const Sx *body, const Sx *arg, int *val, char *why, size_t wn);   /* T-TABLE-SYMREQ */
int dc_find_machine(const DcModule *m, const char *name);
int dc_find_repr(const DcModule *m, const char *name);
int dc_find_abs(const DcModule *m, const char *name);
int dc_find_derive(const DcModule *m, const char *name);
int dc_find_tol(const DcModule *m, const char *name);
int dc_find_meas(const DcModule *m, const char *name);
int dc_carrier_index(const DcCarrier *c, const Sx *v);  /* -1 if absent */
/* spec 5.3 l.1810-1812: forward closure of the marked starts in[] under succ (model.c). */
size_t dc_forward_closure(size_t n, int *in, size_t maxs, size_t (*succ)(void *ctx, int x, int *out), void *ctx);
/* M2 value carriers and rational literals. */
int dc_value_carrier(DcModule *m, const char *name);    /* -1 if not a value type */
int dc_value_add(DcCarrier *c, const Sx *v);            /* index, -1 on error */
int dc_sx_rat(const Sx *v, DcRat *out);                 /* (Rat p q) or integer; 0 ok */
DcRat dc_tol_dist(const DcModule *m, int tol, int i, int j, int *ovf);  /* distance in [0,1] */
/* 1 when name was declared by a declaration outside the M0 fragment. */
int dc_is_skipped(const DcModule *m, const char *name);
/* The reason a skipped declaration is outside the fragment, naming the form, or "" when none was recorded
 * (Bool Observe maps, type-form maps, Like machines and the declarations that are skipped because they use one). */
const char *dc_skip_why(const DcModule *m, const char *name);

void dc_sha256_hex(const char *data, size_t n, char out[65]);
#endif
