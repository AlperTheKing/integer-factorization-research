/* A diagnostic provider returning the documented unsplit [n] partition. */
#include <stdint.h>
#include <stdlib.h>
#include <gmp.h>

mpz_t *cross_test_siqs(const mpz_t n,uint32_t *count,uint32_t start,
                       int verbose,uint32_t threads,uint32_t flags) {
    if(start!=1000 || verbose || threads!=1 || flags) abort();
    mpz_t *p=malloc(sizeof(mpz_t));
    if(!p) abort();
    mpz_init_set(p[0],n);
    *count=1;
    return p;
}
void cross_test_free(mpz_t *p,uint32_t count) {
    if(!p || count!=1) abort();
    mpz_clear(p[0]);
    free(p);
}
