#ifndef ASAL_ADIC_BENCH_MODES_H
#define ASAL_ADIC_BENCH_MODES_H
#include "native_api.h"

enum { STOCK,CLASSICAL,ADIC,FLINT,PARI };
typedef struct { const char *name; unsigned service,mode,tighten; } Spec;
static const Spec specs[]={
    {"stock",STOCK,0,0}, {"classical",CLASSICAL,0,0}, {"FLINT",FLINT,0,0}, {"PARI",PARI,0,0},
    {"base0",ADIC,0,0}, {"odd-direct0",ADIC,1,0}, {"odd-opt0",ADIC,2,0},
    {"both-direct0",ADIC,3,0}, {"both-opt0",ADIC,4,0}, {"dyad-direct0",ADIC,5,0}, {"dyad-opt0",ADIC,6,0},
    {"base2",ADIC,0,2}, {"odd-direct2",ADIC,1,2}, {"odd-opt2",ADIC,2,2},
    {"both-direct2",ADIC,3,2}, {"both-opt2",ADIC,4,2}, {"dyad-direct2",ADIC,5,2}, {"dyad-opt2",ADIC,6,2},
};
enum { N_SPEC=sizeof(specs)/sizeof(*specs), CLASSICAL_IDX=1, DISABLED_IDX=4 };
typedef AdicStats Audit;
#define AUDIT_COLUMNS "attempts\tpolys\tpositions\tsurvivors"
static void configure(Spec s,int counted)
{
    (void)counted;
    ad_mode=s.mode;
    ad_tighten=s.tighten;
    ad_stats=(Audit){0};
}
static Audit audit_result(Spec s)
{
    return s.service==ADIC ? ad_stats : (Audit){0};
}
static void print_audit(Audit s)
{
    printf("%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64,s.attempts,s.polys,s.positions,s.survivors);
}
#endif
