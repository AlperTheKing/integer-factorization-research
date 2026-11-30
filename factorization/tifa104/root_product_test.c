#include <inttypes.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include "x_tree.h"

extern void tifa_init_factor_base_product(mpz_ptr, const uint32_t *, size_t);

static unsigned trials;

static void check(uint32_t *data, uint32_t n)
{
    mpz_t actual, reference;
    mpz_init_set_ui(reference,1);
    int positive=1;
    for (uint32_t i=0; i<n; ++i) {
        mpz_mul_ui(reference,reference,data[i]);
        positive &= data[i]!=0;
    }
    tifa_init_factor_base_product(actual,data,n);
    if (mpz_cmp(actual,reference)) abort();
    if (n && positive) {
        uint32_array_t array={.length=n,.alloced=n,.data=data};
        mpz_tree_t *old=prod_tree_ui(&array);
        if (!old->length || mpz_cmp(actual,old->data[0])) abort();
        free_mpz_tree(old);
    }
    mpz_clear(reference);
    mpz_clear(actual);
    ++trials;
}

int main(void)
{
    uint32_t values[4097];
    const uint32_t p[]={2,3,5,31,127,251,1009,65537,2147483647u,4294967291u};
    uint32_t seed=52663;
    for (uint32_t n=0; n<=513; ++n) {
        for (uint32_t i=0; i<n; ++i) {
            seed=seed*1664525u+1013904223u;
            values[i]=p[(seed>>16)%(sizeof(p)/sizeof(*p))];
        }
        check(values,n);
        for (uint32_t i=0; i<n; ++i) values[i]=UINT32_MAX;
        check(values,n);
        if (n) values[n/2]=0;
        check(values,n);
    }
    const unsigned lengths[]={1023,1024,1025,4095,4096,4097};
    for (size_t j=0; j<sizeof(lengths)/sizeof(*lengths); ++j) {
        for (uint32_t i=0; i<lengths[j]; ++i) values[i]=p[i%(sizeof(p)/sizeof(*p))];
        check(values,lengths[j]);
    }
    check(NULL,0);
    printf("%u independent GMP product checks passed\n",trials);
    return 0;
}
