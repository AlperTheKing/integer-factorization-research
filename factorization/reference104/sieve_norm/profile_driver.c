#include <gmp.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <dlfcn.h>
#include "siqs.h"
typedef int (*verdict_fn)(mpz_srcptr);
int main(int argc,char **argv) {
    if (argc!=3) return 2;
    unsigned cap=(unsigned)strtoul(argv[1],NULL,10);
    if (cap<1 || cap>2) return 2;
    void *handle=dlopen(argv[2],RTLD_NOW|RTLD_LOCAL);
    verdict_fn verdict=handle?(verdict_fn)dlsym(handle,"a4pair_mpz"):NULL;
    if (!verdict) return 2;
    char hex[128];
    mpz_t n,product;
    mpz_inits(n,product,NULL);
    while (scanf("%127s",hex)==1) {
        if (mpz_set_str(n,hex,16)!=0) return 2;
        printf("BEGIN %s\n",hex);
        uint32_t count=0;
        mpz_t *f=gmp_siqs(n,&count,0,1,cap,0);
        if (count!=2) return 3;
        if (mpz_cmp(f[0],f[1])>0) mpz_swap(f[0],f[1]);
        mpz_mul(product,f[0],f[1]);
        const int p=verdict(f[0]),q=verdict(f[1]);
        if (mpz_cmp(product,n)!=0 || p<1 || q<1) return 3;
        gmp_printf("END %Zx %Zx %d %d\n",f[0],f[1],p,q);
        gmp_siqs_free(f,count);
    }
    mpz_clears(n,product,NULL);
    return 0;
}
