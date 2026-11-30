#include <gmp.h>
#include <dlfcn.h>
#include <flint/fmpz.h>
#include <inttypes.h>
#include <mach/mach_time.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "qs_checkpoint.h"
#define TIFA
#include "hybrid_range_adapter.c"

checkpoint_t qc;
mpz_t qc_factor;
static mach_timebase_info_data_t timebase;
uint64_t qc_clock(void) {
    return (uint64_t)(((__uint128_t)mach_absolute_time()*timebase.numer)/timebase.denom);
}
static int is_prime(const mpz_t a) {
    fmpz_t x;
    fmpz_init(x);
    fmpz_set_mpz(x,a);
    int result=fmpz_is_prime(x);
    fmpz_clear(x);
    return result;
}
int main(int argc,char **argv) {
    if (argc!=2 || mach_timebase_info(&timebase)!=0) return 2;
    void *lib=dlopen(argv[1],RTLD_LOCAL|RTLD_NOW);
    if (!lib) return 3;
    int (*ref)(const mpz_t,mpz_t,mpz_t)=dlsym(lib,"range_factor");
    if (!ref) return 3;
    flint_set_num_threads(1);
    mpz_t n,p,q,product;
    mpz_inits(n,p,q,product,qc_factor,NULL);
    char line[256],hex[150],mode,extra;
    double threshold;
    while (fgets(line,sizeof(line),stdin)) {
        if (sscanf(line," %c %lf %149s %c",&mode,&threshold,hex,&extra)!=3 ||
            !strchr("SNAGR",mode) || mpz_set_str(n,hex,16) || mpz_sgn(n)<=0) return 2;
        memset(&qc,0,sizeof(qc)); qc.mode=mode; qc.threshold=threshold;
        qc.begin_ns=qc_clock();
        if (!(mode=='S' ? ref(n,p,q) : range_factor(n,p,q))) abort();
        mpz_mul(product,p,q);
        if (mpz_cmp(product,n) || !is_prime(p) || !is_prime(q) || mpz_cmp(p,q)==0) abort();
        if (mpz_cmp(p,q)>0) mpz_swap(p,q);
        uint64_t done=qc_clock();
        gmp_printf("%c\t%Zx\t%Zx\t%Zx\t%"PRIu64"\t%d\t%"PRIu64"\t%u\t%u\t%u\t%u\t%u\t%d\t%d\t%u\t%u\t%"PRIu64"\t%"PRIu64"\n",
                   mode,n,p,q,done-qc.begin_ns,qc.seen,qc.positions,qc.gained,qc.pairs,
                   qc.stored,qc.target,qc.candidates,qc.tried,qc.hit,qc.b1,qc.curves,
                   qc.block_ns,qc.seen ? done-qc.before_block : 0);
    }
    mpz_clears(n,p,q,product,qc_factor,NULL);
    return ferror(stdin)?2:0;
}
