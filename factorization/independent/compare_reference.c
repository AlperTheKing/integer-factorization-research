/* Single-threaded, warm native reference for the balanced 72–104-bit comparison. */
#include "kmpqs.h"
#include <flint/fmpz.h>
#include <flint/fmpz_factor.h>
#include <flint/ulong_extras.h>
#include <gmp.h>
#include <stdint.h>
#include <stdlib.h>

typedef struct {
    void *small;
    void *large;
} Reference;
unsigned lp_policy=1, lp_observed;
void *lp_kmpqs1_ctx_new(void), *lp_kmpqs3_ctx_new(void);
void lp_kmpqs1_ctx_free(void *), lp_kmpqs3_ctx_free(void *);
int lp_kmpqs1_run(void *,mpz_t,size_t,mpz_t **);
int lp_kmpqs3_run(void *,mpz_t,size_t,mpz_t **);

void *comparison_create(void)
{
    _Static_assert(sizeof(unsigned long)==8,"64-bit unsigned long required");
    flint_set_num_threads(1);
    Reference *ref=calloc(1,sizeof(*ref));
    if (!ref) return NULL;
    ref->small=lp_kmpqs1_ctx_new();
    ref->large=lp_kmpqs3_ctx_new();
    if (!ref->small || !ref->large) abort();
    return ref;
}

void comparison_free(void *handle)
{
    Reference *ref=handle;
    lp_kmpqs1_ctx_free(ref->small);
    lp_kmpqs3_ctx_free(ref->large);
    free(ref);
}

static int checked_pair(__uint128_t n,uint64_t a,uint64_t b,uint64_t out[2])
{
    if (a==b || a<2 || b<2 || (__uint128_t)a*b!=n || !n_is_prime(a) || !n_is_prime(b)) return 0;
    out[0]=a<b ? a:b;
    out[1]=a<b ? b:a;
    return 1;
}

/* The candidate only needs to supply one factor. Division and proof are charged. */
int comparison_verify(uint64_t hi,uint64_t lo,uint64_t d,uint64_t out[2])
{
    __uint128_t n=(__uint128_t)hi<<64 | lo;
    if (d<2) return 0;
    __uint128_t b=n/d;
    return b<=UINT64_MAX && checked_pair(n,d,(uint64_t)b,out);
}

int comparison_proved_pair(uint64_t hi,uint64_t lo,uint64_t a,uint64_t b,uint64_t out[2])
{
    return checked_pair((__uint128_t)hi<<64 | lo,a,b,out);
}

/* 1 means classical MPQS returned the pair, 2 means the exact FLINT fallback ran. */
int comparison_classical(void *handle,uint64_t hi,uint64_t lo,uint64_t out[2])
{
    Reference *ref=handle;
    if (!ref || !hi) return 0;
    unsigned bits=128-(unsigned)__builtin_clzll(hi);
    if (bits<72 || bits>104) return 0;
    uint64_t words[2]={lo,hi};
    __uint128_t word=(__uint128_t)hi<<64 | lo;
    mpz_t n;
    mpz_init(n);
    mpz_import(n,2,-1,sizeof(*words),0,0,words);
    mpz_t *parts=NULL;
    lp_policy=1;
    int count=bits<=KMPQS1_MAX_BITS ? lp_kmpqs1_run(ref->small,n,104,&parts) :
                                      lp_kmpqs3_run(ref->large,n,104,&parts);
    int status=0;
    if (count==2 && parts && mpz_fits_ulong_p(parts[0]) && mpz_fits_ulong_p(parts[1]) &&
        checked_pair(word,mpz_get_ui(parts[0]),mpz_get_ui(parts[1]),out)) {
        status=1;
    } else {
        fmpz_t input;
        fmpz_factor_t factors;
        fmpz_init(input);
        fmpz_set_mpz(input,n);
        fmpz_factor_init(factors);
        fmpz_factor(factors,input);
        if (factors->num==2 && factors->exp[0]==1 && factors->exp[1]==1)
            status=2*checked_pair(word,fmpz_get_ui(factors->p),fmpz_get_ui(factors->p+1),out);
        fmpz_factor_clear(factors);
        fmpz_clear(input);
    }
    mpz_clear(n);
    return status;
}

uint64_t comparison_miss(uint64_t hi,uint64_t lo) { (void)hi; (void)lo; return 0; }
