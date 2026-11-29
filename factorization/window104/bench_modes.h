#ifndef ASAL_WINDOW_BENCH_MODES_H
#define ASAL_WINDOW_BENCH_MODES_H
#include "native_api.h"
#include <string.h>

enum { STOCK,CLASSICAL,ADIC,FLINT,PARI };
typedef struct {
    const char *name;
    unsigned service,geometry,divisor,table_divisor;
} Spec;
static const Spec specs[]={
    {"stock",STOCK,0,1,1}, {"classical",CLASSICAL,0,1,1},
    {"FLINT",FLINT,0,1,1}, {"PARI",PARI,0,1,1}, {"disabled",ADIC,0,1,1},
#ifdef WINDOW_REPLAY
    {"two-2",ADIC,3,2,1}, {"priority-1",ADIC,4,1,1}, {"priority-4",ADIC,4,4,1},
    {"priority-16",ADIC,4,16,1}, {"chron-1",ADIC,5,1,1}, {"chron-4",ADIC,5,4,1},
    {"chron-16",ADIC,5,16,1},
#else
    {"table-2",ADIC,0,1,2}, {"center-2",ADIC,1,2,1}, {"one-2",ADIC,2,2,1}, {"two-2",ADIC,3,2,1},
    {"table-4",ADIC,0,1,4}, {"center-4",ADIC,1,4,1}, {"one-4",ADIC,2,4,1}, {"two-4",ADIC,3,4,1},
    {"table-8",ADIC,0,1,8}, {"center-8",ADIC,1,8,1}, {"one-8",ADIC,2,8,1}, {"two-8",ADIC,3,8,1},
#endif
    {"independent-2",CLASSICAL,0,1,2}, {"independent-4",CLASSICAL,0,1,4},
    {"independent-8",CLASSICAL,0,1,8}
};
enum { N_SPEC=sizeof(specs)/sizeof(*specs), CLASSICAL_IDX=1, DISABLED_IDX=4 };
typedef WindowStats Audit;
#define AUDIT_COLUMNS "attempts\tpolys\tpositions\tfull_positions\tsurvivors"

typedef int (*RowFn)(int,uint16_t *,const uint16_t *);
int ad_kmpqs1_param(int,uint16_t *,const uint16_t *);
int ad_kmpqs3_param(int,uint16_t *,const uint16_t *);
int silent_kmpqs1_param(int,uint16_t *,const uint16_t *);
int silent_kmpqs3_param(int,uint16_t *,const uint16_t *);
int lp_kmpqs1_param(int,uint16_t *,const uint16_t *);
int lp_kmpqs3_param(int,uint16_t *,const uint16_t *);

/* Each fixed policy could install its 406-byte tables once in a deployment.
   The benchmark swaps the stored tables outside timing to interleave methods. */
static void select_table(unsigned divisor,unsigned kernel)
{
    static unsigned current[3], prepared;
    static uint16_t tables[4][2][KMPQS3_NROWS][7];
    static const RowFn fn[3][2]={
        {silent_kmpqs1_param,silent_kmpqs3_param},{ad_kmpqs1_param,ad_kmpqs3_param},
        {lp_kmpqs1_param,lp_kmpqs3_param}};
    static const unsigned rows[]={KMPQS1_NROWS,KMPQS3_NROWS};
    if (current[kernel]==divisor) return;
    if (!prepared) {
        for (unsigned v=0;v<2;++v) for (unsigned r=0;r<rows[v];++r) {
            uint16_t *orig=tables[0][v][r];
            if (fn[0][v]((int)r,orig,NULL)) abort();
            for (unsigned idx=1;idx<=3;++idx) {
                unsigned d=1u<<idx;
                uint16_t *t=tables[idx][v][r];
                memcpy(t,orig,sizeof(tables[0][0][0]));
                unsigned blocks=((unsigned)orig[6]+128u*d)/(256u*d);
                t[6]=(uint16_t)(256u*(blocks ? blocks : 1));
            }
        }
        prepared=1;
    }
    unsigned table=(unsigned)__builtin_ctz(divisor);
    if (table>3) abort();
    for (unsigned v=0;v<2;++v) for (unsigned r=0;r<rows[v];++r)
        if (fn[kernel][v]((int)r,NULL,tables[table][v][r])) abort();
    current[kernel]=divisor;
}

static void configure(Spec s,int counted)
{
    if (s.service==ADIC) select_table(s.table_divisor,counted);
    if (s.service==CLASSICAL) select_table(s.table_divisor,2);
    win_mode=s.geometry;
    win_divisor=s.divisor;
    if (counted) win_stats=(Audit){0};
}

static Audit audit_result(Spec s)
{
    return s.service==ADIC ? win_stats : (Audit){0};
}

static void print_audit(Audit s)
{
    printf("%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64,
           s.attempts,s.polys,s.positions,s.full_positions,s.survivors);
}
#endif
