#include "paired.h"
enum { STOCK,CLASSICAL,ADIC,FLINT,PARI };
#ifndef PAIR_REFINED
typedef struct { const char *name; unsigned service,mode; } Spec;
static const Spec specs[]={
    {"stock",STOCK,0},{"classical",CLASSICAL,0},{"disabled",ADIC,PAIR_DISABLED},
    {"root16",ADIC,PAIR_16},{"root64",ADIC,PAIR_64},{"shift64",ADIC,PAIR_SHIFT},
    {"all64",ADIC,PAIR_ALL},{"uniform",ADIC,PAIR_UNIFORM}
};
#else
typedef struct { const char *name; unsigned service,mode,cap,bits,recip; } Spec;
static const Spec specs[]={
    {"classical",CLASSICAL,0,0,0,0},{"disabled",ADIC,PAIR_DISABLED,0,0,0},
    {"div16-4",ADIC,PAIR_16,16,4,0},{"rec16-4",ADIC,PAIR_16,16,4,1},
    {"rec8-8",ADIC,PAIR_16,8,8,1},{"rec16-8",ADIC,PAIR_16,16,8,1},
    {"rec32-8",ADIC,PAIR_64,32,8,1},{"rec64-8",ADIC,PAIR_64,64,8,1},
    {"rec16-12",ADIC,PAIR_16,16,12,1},{"rec64-12",ADIC,PAIR_64,64,12,1},
    {"shift32-8",ADIC,PAIR_SHIFT,32,8,1}
};
#endif
#ifdef PAIR_REFINED
enum { N_SPEC=sizeof(specs)/sizeof(*specs),CLASSICAL_IDX=0,DISABLED_IDX=1 };
#else
enum { N_SPEC=sizeof(specs)/sizeof(*specs),CLASSICAL_IDX=1 };
#endif
typedef PairStats Audit;
#define AUDIT_COLUMNS "polys\tvisits\tpromoted\tcandidates\tfull\tpairs\tpromoted_pairs\tnative_lost"
static void configure(Spec s,int counted)
{
    pair_counting=counted && s.service==ADIC;
    pair_mode=s.mode;
#ifdef PAIR_REFINED
    pair_cap=s.cap;
    pair_bits=s.bits;
    pair_recip=s.recip;
#endif
    if (pair_counting) pair_stats=(PairStats){0};
}
static Audit audit_result(Spec s) { return s.service==ADIC ? pair_stats : (PairStats){0}; }
static void print_audit(Audit s)
{
    printf("%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64,
           s.polys,s.visits,s.promoted,s.candidates,s.full,s.pairs,s.promoted_pairs,s.native_lost);
}
