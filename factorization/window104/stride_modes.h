#define ADIC_SENSITIVITY 1
#include "stride.h"
enum { STOCK,CLASSICAL,ADIC,FLINT,PARI };
#ifdef STRIDE_FOLLOWUP
typedef struct { const char *name; unsigned service,mode,level,complement,every; } Spec;
static const Spec specs[]={
    {"classical",CLASSICAL,0,0,0,0},{"disabled",ADIC,0,0,0,0},
    {"even-dense",ADIC,STRIDE_DENSE,3,0,0},{"even-compressed",ADIC,STRIDE_COMPRESSED,3,0,0},
    {"even-inplace",ADIC,STRIDE_INPLACE,3,0,0},{"odd-compressed",ADIC,STRIDE_COMPRESSED,3,1,0},
    {"odd-inplace",ADIC,STRIDE_INPLACE,3,1,0},
    {"every2",ADIC,STRIDE_INPLACE,3,0,2},{"every4",ADIC,STRIDE_INPLACE,3,0,4},
    {"every8",ADIC,STRIDE_INPLACE,3,0,8},{"every4-dense",ADIC,STRIDE_DENSE,3,0,4}
};
#else
typedef struct { const char *name; unsigned service,mode,level,complement; } Spec;
static const Spec specs[]={
    {"classical",CLASSICAL,0,0,0},{"disabled",ADIC,0,0,0},{"stock",STOCK,0,0,0},
    {"even-dense",ADIC,STRIDE_DENSE,3,0},{"even-compressed",ADIC,STRIDE_COMPRESSED,3,0},
    {"odd-dense",ADIC,STRIDE_DENSE,3,1},{"odd-compressed",ADIC,STRIDE_COMPRESSED,3,1},
    {"v4-dense",ADIC,STRIDE_DENSE,4,0},{"v4-compressed",ADIC,STRIDE_COMPRESSED,4,0},
    {"v5-dense",ADIC,STRIDE_DENSE,5,0},{"v5-compressed",ADIC,STRIDE_COMPRESSED,5,0}
};
#endif
enum { N_SPEC=sizeof(specs)/sizeof(*specs), CLASSICAL_IDX=0, DISABLED_IDX=1 };
typedef StrideStats Audit;
#ifdef STRIDE_FOLLOWUP
#define AUDIT_COLUMNS "attempts\tpolys\tselected\tpainted\tcandidates\tdigest"
#else
#define AUDIT_COLUMNS "attempts\tpolys\tselected\tpainted\tcandidates"
#endif
static void configure(Spec s,int counted)
{
    stride_mode=s.mode; stride_level=s.level; stride_complement=s.complement;
#ifdef STRIDE_FOLLOWUP
    stride_every=s.every;
#endif
    if (counted) stride_stats=(StrideStats){.digest=UINT64_C(14695981039346656037)};
}
static Audit audit_result(Spec s) { return s.service==ADIC ? stride_stats : (StrideStats){0}; }
static void print_audit(Audit s)
{
    printf("%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64,
           s.attempts,s.polys,s.selected,s.painted,s.candidates);
#ifdef STRIDE_FOLLOWUP
    printf("\t%" PRIx64,s.digest);
#endif
}
