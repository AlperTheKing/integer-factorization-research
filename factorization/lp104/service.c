/* Only the MPQS multiplier policy changes between each matched pair. */
#define _POSIX_C_SOURCE 200809L
#include "../batch104/experiment.h"
#include "kmpqs.h"
#include <inttypes.h>
#include <stdio.h>
#include <time.h>

void *lp_kmpqs1_ctx_new(void);
void *lp_kmpqs3_ctx_new(void);
void lp_kmpqs1_ctx_free(void *);
void lp_kmpqs3_ctx_free(void *);
int lp_kmpqs1_run(void *, mpz_t, size_t, mpz_t **);
int lp_kmpqs3_run(void *, mpz_t, size_t, mpz_t **);
unsigned lp_policy, lp_observed;
static void *patched1, *patched3;

static const char *const names[] = {
    "FLINT", "PARI", "direct-KMPQS", "YAFU-size-KMPQS", "Edwards-default-KMPQS", "width-prefix",
    "direct-layout-rank1", "direct-moment0", "direct-moment1/4",
    "width-layout-rank1", "width-moment0", "width-moment1/4"
};

/* Only batch104/qs.c is compiled with kmpqs_factor_ctx renamed to this symbol.
   Its public partition checks and perfect-power handling are used on every path. */
int service_kmpqs_factor_ctx(kmpqs_ctx_t *ctx, mpz_t n, size_t bits, mpz_t **factors)
{
    if (!lp_policy) return kmpqs_factor_ctx(ctx,n,bits,factors);
    if (mpz_sizeinbase(n,2)>KMPQS1_MAX_BITS)
        return lp_kmpqs3_run(patched3,n,bits,factors);
    return lp_kmpqs1_run(patched1,n,bits,factors);
}

static uint64_t ns(void)
{
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC,&t)) abort();
    return (uint64_t)t.tv_sec*1000000000u+(uint64_t)t.tv_nsec;
}

void service_init(void)
{
    uint64_t start=ns();
    back_init();
    uint64_t native=ns();
    batch_init();
    uint64_t tree=ns();
    lp_policy=0;
    qs_init();
    uint64_t stock=ns();
    patched1=lp_kmpqs1_ctx_new();
    patched3=lp_kmpqs3_ctx_new();
    if (!patched1 || !patched3) abort();
    /* Same two fixed warm-up integers as stock qs_init. */
    Word warm=(((Word)1<<61)-1)*65537;
    mpz_t n, *f=NULL;
    mpz_init(n);
    lp_policy=4;
    word_to_mpz(n,warm);
    (void)service_kmpqs_factor_ctx(NULL,n,104,&f);
    word_to_mpz(n,warm*67108859);
    (void)service_kmpqs_factor_ctx(NULL,n,104,&f);
    lp_policy=0;
    mpz_clear(n);
    printf("# setup_wall_ns native=%" PRIu64 " tree=%" PRIu64 " stock=%" PRIu64
           " score_copy=%" PRIu64 " tree_bytes=%zu\n",native-start,tree-native,
           stock-tree,ns()-stock,batch_owned_bytes());
}

void service_clear(void)
{
    lp_kmpqs1_ctx_free(patched1);
    lp_kmpqs3_ctx_free(patched3);
    qs_clear();
    batch_clear();
    back_clear();
}

const char *service_name(unsigned method)
{
    if (method>=sizeof(names)/sizeof(*names)) abort();
    return names[method];
}

void service(Word n, Factors *out, unsigned method)
{
    if (!n || n>>104 || method>=sizeof(names)/sizeof(*names)) abort();
    out->count=0;
    static const unsigned policies[]={0,0,0,0,0,0,4,1,2,4,1,2};
    static const unsigned backends[]={0,1,11,12,14,18,11,11,11,18,18,18};
    lp_policy=policies[method];
    if (method<2) back_factor(n,out,method);
    else batch_factor(&n,out,1,0,backends[method]);
}
