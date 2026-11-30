#define _POSIX_C_SOURCE 200809L
#include <dlfcn.h>
#include <errno.h>
#include <gmp.h>
#include <flint/fmpz.h>
#include <flint/fmpz_factor.h>
#include <inttypes.h>
#include <mach/mach_time.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef int (*factor_fn)(const mpz_t,mpz_t,mpz_t);
extern uint8_t range_route(size_t,const uint32_t*,const uint8_t*,size_t);
static const char *const names[] = {"stock","combined","mainline","embedded"};

static int prime(const mpz_t x) {
    fmpz_t z;
    fmpz_init(z);
    fmpz_set_mpz(z,x);
    int ok=fmpz_is_prime(z);
    fmpz_clear(z);
    return ok;
}

static int valid(const mpz_t n, const mpz_t p, const mpz_t q) {
    if(mpz_cmp_ui(p,1)<=0 || mpz_cmp_ui(q,1)<=0 || mpz_cmp(p,q)==0) return 0;
    mpz_t product;
    mpz_init(product);
    mpz_mul(product,p,q);
    int ok=mpz_cmp(product,n)==0 && prime(p) && prime(q);
    mpz_clear(product);
    return ok;
}

static void recover(const mpz_t n, mpz_t p, mpz_t q) {
    fmpz_t input;
    fmpz_factor_t f;
    fmpz_init(input);
    fmpz_set_mpz(input,n);
    fmpz_factor_init(f);
    fmpz_factor(f,input);
    if(f->num!=2 || f->exp[0]!=1 || f->exp[1]!=1) abort();
    fmpz_get_mpz(p,f->p);
    fmpz_get_mpz(q,f->p+1);
    fmpz_factor_clear(f);
    fmpz_clear(input);
    if(!valid(n,p,q)) abort();
}

int main(int argc, char **argv) {
    if(argc!=4) return 2;
    const int hybrid=!strcmp(argv[2],"hybrid");
    FILE *cfg=fopen(argv[3],"r");
    uint32_t starts[128]; uint8_t choices[128];
    unsigned used=0, start, engine, fixed=4;
    if(!cfg) return 2;
    while(fscanf(cfg,"%u %u",&start,&engine)==2) {
        if(used==128 || engine>=4 || (!used && start!=0) || (used && start<=starts[used-1])) abort();
        starts[used]=start; choices[used++]=(uint8_t)engine;
    }
    if(!used || !feof(cfg)) abort();
    fclose(cfg);
    int load[4]={0};
    if(hybrid) {
        for(unsigned i=0;i<used;++i) load[choices[i]]=1;
    } else{
        for(unsigned i=0;i<4;i++) if(!strcmp(argv[2],names[i])) fixed=i;
        if(fixed>=4) return 2;
        load[fixed]=1;
    }
    factor_fn solve[4]={0};
    for(unsigned i=0;i<4;i++) {
        if(!load[i]) continue;
        char path[4096];
        if(snprintf(path,sizeof(path),"%s/%s.dylib",argv[1],names[i])>=(int)sizeof(path)) return 2;
        void *lib=dlopen(path,RTLD_NOW|RTLD_LOCAL);
        if(!lib) {fprintf(stderr,"%s\n",dlerror());return 2;}
        solve[i]=(factor_fn)dlsym(lib,"range_factor");
        if(!solve[i]) return 2;
    }
    flint_set_num_threads(1);
    mach_timebase_info_data_t tm;
    if(mach_timebase_info(&tm)!=0 || !tm.denom) return 2;
    mpz_t n,p,q;
    mpz_inits(n,p,q,NULL);
    char line[256], extra;
    while(fgets(line,sizeof(line),stdin)) {
        char hex[200];
        if(sscanf(line,"%199s %c",hex,&extra)!=1 || mpz_set_str(n,hex,16) || mpz_sgn(n)<=0) return 2;
        uint64_t then=mach_absolute_time();
        unsigned arm=hybrid?range_route(mpz_sizeinbase(n,2),starts,choices,used):fixed;
        int fallback=(!solve[arm](n,p,q) || !valid(n,p,q));
        if(fallback) recover(n,p,q);
        if(mpz_cmp(p,q)>0) mpz_swap(p,q);
        uint64_t ns=(uint64_t)((__uint128_t)(mach_absolute_time()-then)*tm.numer/tm.denom);
        gmp_printf("%Zx\t%s\t%Zx\t%Zx\t%d\t%" PRIu64 "\n",n,names[arm],p,q,fallback,ns);
    }
    mpz_clears(n,p,q,NULL);
    return ferror(stdin)?2:0;
}
