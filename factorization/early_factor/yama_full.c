// Complete factoring through unmodified Yamaquasi Auto in the common verifier.
#include "driver.h"
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

extern int32_t yama_auto(const uint64_t (*)[8],uint64_t (*)[8],size_t);
unsigned uniform_tifa_calls,uniform_pari_fallbacks;

void uniform_tifa_setup(void) {}

static long fallback(struct entry **out,mpz_srcptr n) {
    ++uniform_pari_fallbacks;
    long count=pp_pari_factor(out,n);
    if (count<=0) abort();
    return count;
}

long uniform_tifa_factor(struct entry **out,mpz_srcptr n,unsigned long scale) {
    *out=NULL;
    if (mpz_sgn(n)<=0 || scale!=1) abort();
    if (mpz_cmp_ui(n,1)==0) return 0;
    ++uniform_tifa_calls;
    size_t bits=mpz_sizeinbase(n,2);
    if (bits>512) return fallback(out,n);
    uint64_t words[8]={0};
    size_t used=0;
    mpz_export(words,&used,-1,sizeof(uint64_t),0,0,n);
    if (used<1 || used>8) abort();
    // At most floor(log2(n)) prime factors counting repetitions.
    uint64_t (*parts)[8]=malloc(bits*sizeof(*parts));
    if (!parts) abort();
    int32_t count=yama_auto(&words,parts,bits);
    if (!count) {
        free(parts);
        return fallback(out,n);
    }
    if (count<0 || (size_t)count>bits) abort();
    struct entry *v=calloc((size_t)count,sizeof(*v));
    if (!v) abort();
    mpz_t rem;
    mpz_init_set(rem,n);
    for (int32_t i=0; i<count; ++i) {
        mpz_init(v[i].p);
        mpz_import(v[i].p,8,-1,sizeof(uint64_t),0,0,parts[i]);
        v[i].e=1;
        if (mpz_cmp_ui(v[i].p,1)<=0 || !mpz_divisible_p(rem,v[i].p)) abort();
        mpz_divexact(rem,rem,v[i].p);
    }
    if (mpz_cmp_ui(rem,1)!=0) abort();
    mpz_clear(rem);
    free(parts);
    *out=v;
    return count;
}
