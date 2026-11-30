#include <gmp.h>
#include <flint/fmpz.h>
#include <dlfcn.h>
#include <inttypes.h>
#include <mach/mach_time.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

extern uint64_t solver_split(uint64_t,uint64_t,uint32_t,uint64_t*);
typedef int (*tifa_fn)(const mpz_t,mpz_t,mpz_t);

static int prime(const mpz_t value) {
    fmpz_t tmp;
    fmpz_init(tmp);
    fmpz_set_mpz(tmp,value);
    const int proven=fmpz_is_prime(tmp);
    fmpz_clear(tmp);
    return proven;
}

int main(int argc,char **argv) {
    if (argc!=2) return 2;
    void *lib=dlopen(argv[1],RTLD_LOCAL|RTLD_NOW);
    if (!lib) return 2;
    tifa_fn retained=(tifa_fn)dlsym(lib,"range_factor");
    if (!retained) return 2;
    flint_set_num_threads(1);
    mach_timebase_info_data_t scale;
    if (mach_timebase_info(&scale)!=0 || !scale.denom) return 2;
    mpz_t n,p,q,prod;
    mpz_inits(n,p,q,prod,NULL);
    char line[200],hex[128],extra;
    unsigned exponent;
    while (fgets(line,sizeof(line),stdin)) {
        if (sscanf(line,"%u %127s %c",&exponent,hex,&extra)!=2 ||
            mpz_set_str(n,hex,16) || mpz_sgn(n)<=0) return 2;
        uint64_t counts[5]={0};
        uint64_t start=mach_absolute_time();
        uint64_t factor=0;
        if (exponent) factor=solver_split(mpz_getlimbn(n,1),mpz_getlimbn(n,0),exponent,counts);
        if (factor) {
            if (!mpz_divisible_ui_p(n,factor)) abort();
            mpz_set_ui(p,factor);mpz_divexact_ui(q,n,factor);
        }else if (!retained(n,p,q)) abort();
        mpz_mul(prod,p,q);
        if (mpz_cmp(prod,n) || mpz_cmp(p,q)==0 || !prime(p) || !prime(q)) abort();
        if (mpz_cmp(p,q)>0) mpz_swap(p,q);
        uint64_t ns=(uint64_t)(((__uint128_t)(mach_absolute_time()-start)*scale.numer)/scale.denom);
        gmp_printf("%u\t%Zx\t%Zx\t%Zx\t%"PRIu64"\t%d",exponent,n,p,q,ns,factor!=0);
        for (int i=0;i<5;i++) printf("\t%"PRIu64,counts[i]);
        putchar('\n');
    }
    mpz_clears(n,p,q,prod,NULL);
    return ferror(stdin)?2:0;
}
