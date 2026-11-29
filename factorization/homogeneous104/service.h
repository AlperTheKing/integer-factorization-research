#ifndef ASAL_HOMOGENEOUS_SERVICE
#define ASAL_HOMOGENEOUS_SERVICE
#include "../cfrac104/fused_bench_hook.h"
typedef struct {
    unsigned attempts,native_polys,side_polys,bands,side_rows,native_rows,source;
    uint64_t slots,painted,primitive,qualified;
    size_t workspace;
} HMStats;
extern HMStats hm_stats;
extern unsigned hm_last,hm_den,hm_integer;
int hm_begin(const mpz_t,unsigned,const unsigned *,unsigned,double,unsigned);
int hm_side(uint64_t,int64_t,unsigned,unsigned,const uint16_t *,const uint16_t *,
            const uint16_t *,const uint8_t *,unsigned,unsigned,unsigned);
int hm_pending(void);
void hm_end(void);
size_t hm_plan_bytes(void);
#endif
