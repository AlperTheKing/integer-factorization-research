/* Standalone diagnostic. Register GMP hooks before constructing any GMP objects. */
#include <gmp.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include "x_tree.h"

static size_t current, peak;
static void resize_account(size_t from, size_t to) {
    if (current < from) abort();
    current=current-from+to;
    if (current>peak) peak=current;
}
static void *allocate(size_t n) {
    void *p=malloc(n);
    if (!p) abort();
    resize_account(0,n);
    return p;
}
static void *resize(void *p,size_t old,size_t n) {
    void *q=realloc(p,n);
    if (!q) abort();
    resize_account(old,n);
    return q;
}
static void release(void *p,size_t n) {
    resize_account(n,0);
    free(p);
}
extern void tifa_init_factor_base_product(mpz_ptr,const uint32_t *,size_t);

int main(void) {
    const unsigned sizes[]={64,128,200,256,512,1024};
    uint32_t primes[1024];
    unsigned found=0;
    for (unsigned n=2; found<1024; ++n) {
        unsigned i=0;
        while (i<found && primes[i]*primes[i]<=n && n%primes[i]) ++i;
        if (i==found || primes[i]*primes[i]>n) primes[found++]=n;
    }
    mp_set_memory_functions(allocate,resize,release);
    puts("primes\tstock_tree_bytes_including_context_pointer\tpacked_root_bytes_including_context_mpz\tpeak_gmp_allocated_bytes");
    for (unsigned i=0; i<sizeof(sizes)/sizeof(*sizes); ++i) {
        size_t n=sizes[i], leaves=1, levels=1;
        while (leaves<n) { leaves*=2; ++levels; }
        size_t tree=sizeof(mpz_tree_t*)+sizeof(mpz_tree_t)+(2*leaves-1)*sizeof(mpz_t)+leaves*levels*sizeof(mp_limb_t);
        mpz_t result;
        peak=0;
        tifa_init_factor_base_product(result,primes,n);
        if (!current || !mpz_size(result)) abort();
        printf("%zu\t%zu\t%zu\t%zu\n",n,tree,current+sizeof(mpz_t),peak);
        mpz_clear(result);
        if (current) abort();
    }
}
