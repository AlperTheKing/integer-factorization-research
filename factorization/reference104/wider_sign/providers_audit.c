/* Untimed direct GMP caller for the measured native ABI, independent of u128. */
#include <dlfcn.h>
#include <gmp.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef int (*factor_fn)(mpz_srcptr, mpz_ptr, mpz_ptr, unsigned);
typedef int (*a4_fn)(mpz_srcptr);

int main(int argc, char **argv)
{
    if (argc!=5 || (strcmp(argv[3],"1") && strcmp(argv[3],"2"))) return 2;
    void *native=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL);
    void *a4=dlopen(argv[2],RTLD_NOW|RTLD_LOCAL);
    if (!native || !a4) return 2;
    factor_fn factor=(factor_fn)dlsym(native,"parallel_factor");
    a4_fn decide=(a4_fn)dlsym(a4,"a4pair_mpz");
    if (!factor || !decide) return 2;
    mpz_t n,p,q,prod;
    mpz_inits(n,p,q,prod,NULL);
    int rc=1;
    if (mpz_set_str(n,argv[4],16) || mpz_sizeinbase(n,2)<132 || mpz_sizeinbase(n,2)>192)
        goto finish;
    if (!factor(n,p,q,(unsigned)(argv[3][0]-'0'))) goto finish;
    if (mpz_cmp(p,q)>0) mpz_swap(p,q);
    mpz_mul(prod,p,q);
    if (mpz_cmp(prod,n) || mpz_cmp(p,q)>=0 || mpz_cmp_ui(p,2)<0) goto finish;
    int pv=decide(p), qv=decide(q);
    if ((pv!=1 && pv!=2) || (qv!=1 && qv!=2)) goto finish;
    gmp_printf("%Zx %Zx %Zx %d %d\n",n,p,q,pv,qv);
    rc=0;
finish:
    mpz_clears(n,p,q,prod,NULL);
    return rc;
}
