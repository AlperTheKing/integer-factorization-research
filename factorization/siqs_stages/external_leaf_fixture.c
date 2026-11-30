// Isolated partition generator, linked only to the test executable and test DSO.
#include <stdlib.h>
#include <stdint.h>
#include <gmp.h>
static unsigned recipe;
mpz_t* gmp_siqs(const mpz_t n,uint32_t* count,uint32_t start,int verbosity) {
    if (start!=1000 || verbosity!=0) abort();
    unsigned long items[3];
    switch(recipe) {
    case 0: *count=1; break;
    case 1: items[0]=1009*1013;items[1]=1009UL*1013*1019;*count=2;break;
    case 2: items[0]=1009;items[1]=1009;items[2]=1013;*count=3;break;
    case 3: items[0]=1009;items[1]=1019;*count=2;break;
    case 4: items[0]=1;items[1]=2;*count=2;break;
    default: *count=0;return NULL;
    }
    mpz_t* out=malloc(*count*sizeof(*out));
    if (!out) abort();
    for (uint32_t i=0;i<*count;i++) {
        mpz_init(out[i]);
        if (recipe==0) mpz_set(out[i],n);
        else mpz_set_ui(out[i],items[i]);
    }
    return out;
}
void gmp_siqs_free(mpz_t* parts,uint32_t count) {
    for (uint32_t i=0;i<count;i++) mpz_clear(parts[i]);
    free(parts);
}

#ifdef LEAF_FIXTURE_MAIN
#include "tifa_factor.c"
int main(void) {
    mpz_t n,product,pe;
    mpz_inits(n,product,pe,NULL);
    for (recipe=0;recipe<6;recipe++) {
        mpz_set_ui(n,1009UL*1009*1013);
        if (recipe==1) mpz_mul_ui(n,n,1013UL*1019);
        mpz_array_t* fac=alloc_mpz_array(8);
        uint32_array_t* mult=alloc_uint32_array(8);
        bool ok=external_leaf(fac,mult,n,FIND_COMPLETE_FACTORIZATION);
        if (ok!=(recipe==1 || recipe==2) || fac->length!=mult->length) abort();
        if (ok) {
            mpz_set_ui(product,1);
            for (uint32_t i=0;i<fac->length;i++) {
                if (!mpz_probab_prime_p(fac->data[i],25)) abort();
                mpz_pow_ui(pe,fac->data[i],mult->data[i]);
                mpz_mul(product,product,pe);
            }
            if (mpz_cmp(product,n)!=0) abort();
        } else if (fac->length!=0) abort();
        free_mpz_array(fac);
        free_uint32_array(mult);
    }
    if (leaf_events[LE_ATTEMPT]!=6 || leaf_events[LE_SPLIT]!=2 ||
        leaf_events[LE_OVERLAP]!=2 || leaf_events[LE_COMPOSITE]!=2 ||
        leaf_events[LE_BAD]!=3 || leaf_events[LE_NOSPLIT]!=1) abort();
    mpz_clears(n,product,pe,NULL);
    return 0;
}
#endif
