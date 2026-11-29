/* Two frozen, single-threaded candidate libraries. The driver owns verification and fallback. */
#include "kmpqs.h"
#include <gmp.h>
#include <stdint.h>
#include <stdlib.h>
#ifdef CODEX_DYADIC
#include "../adic104/native_api.h"
#else
#include "../window104/stride.h"
#endif

void *silent_kmpqs1_ctx_new(void), *silent_kmpqs3_ctx_new(void);
void silent_kmpqs1_ctx_free(void *), silent_kmpqs3_ctx_free(void *);
int silent_kmpqs1_run(void *,mpz_t,size_t,mpz_t **);
int silent_kmpqs3_run(void *,mpz_t,size_t,mpz_t **);
unsigned lp_policy=1, lp_observed;
static void *small_context, *large_context;

__attribute__((constructor)) static void start(void)
{
    _Static_assert(sizeof(unsigned long)==8,"64-bit factor words required");
    small_context=silent_kmpqs1_ctx_new();
    large_context=silent_kmpqs3_ctx_new();
    if (!small_context || !large_context) abort();
}

__attribute__((destructor)) static void finish(void)
{
    if (small_context) silent_kmpqs1_ctx_free(small_context);
    if (large_context) silent_kmpqs3_ctx_free(large_context);
}

uint64_t codex_factor(uint64_t high,uint64_t low)
{
    if (!high || !(low&1)) return 0;
    unsigned bits=128u-(unsigned)__builtin_clzll(high);
    if (bits<72 || bits>104) return 0;
#ifdef CODEX_DYADIC
    ad_mode=6;
    ad_tighten=0;
#else
    stride_mode=STRIDE_INPLACE;
    stride_level=3;
    stride_complement=0;
    stride_every=2;
#endif
    uint64_t words[2]={low,high};
    mpz_t n,*parts=NULL;
    mpz_init(n);
    mpz_import(n,2,-1,sizeof(*words),0,0,words);
    int count=bits<=KMPQS1_MAX_BITS ? silent_kmpqs1_run(small_context,n,104,&parts) :
                                     silent_kmpqs3_run(large_context,n,104,&parts);
    mpz_clear(n);
    if (count<=0) return 0;
    /* A positive, malformed result in this balanced two-prime domain is forwarded
       as an invalid claim (1). The shared verifier will reject it. */
    if (count!=2 || !parts || !mpz_fits_ulong_p(parts[0])) return 1;
    return mpz_get_ui(parts[0]);
}
