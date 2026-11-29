#ifndef MULTIMULT104_SERVICE_H
#define MULTIMULT104_SERVICE_H
#include "../cfrac104/fused_bench_hook.h"

typedef struct {
    unsigned attempts,missing,polys[4],choices[4],native_rows,prefix_rows,promoted,source_rank,source;
    size_t workspace;
} MMStats;
extern MMStats mm_stats;
extern unsigned mm_rank,mm_count,mm_limit;
void mm_select(unsigned top,unsigned prefix,unsigned shared,unsigned enabled);
int mm_run1(void *,mpz_t,size_t,mpz_t **);
int mm_run3(void *,mpz_t,size_t,mpz_t **);
size_t mm_plan_bytes(void);
#endif
