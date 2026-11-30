// Single-worker stage clocks. Input and output GMP integers are owned by this process.
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "mont_ecm.h"
extern void *primitive_setup(unsigned);
extern void primitive_clear(void *);
extern bool primitive_factor(const void *,mpz_srcptr,unsigned,mpz_ptr,size_t *);
static uint64_t ticks(clockid_t clock) {
    struct timespec t;
    if (clock_gettime(clock,&t)) abort();
    return (uint64_t)t.tv_sec*1000000000+(uint64_t)t.tv_nsec;
}
int main(int argc,char **argv) {
    if (argc!=3) return 2;
    unsigned mode=atoi(argv[1]),reps=atoi(argv[2]);
    if (mode<1 || mode>11 || reps<1 || reps>1000) return 2;
    uint64_t start=ticks(CLOCK_MONOTONIC);
    void *rust=NULL;mont_ecm_plan_t *native=NULL;
    if (mode<=9) rust=primitive_setup(mode);
    else native=alloc_mont_ecm_plan(mode==10?256:315,mode==10?2112:15750);
    uint64_t setup=ticks(CLOCK_MONOTONIC)-start;
    mpz_t n,d; mpz_inits(n,d,NULL);
    char input[128];
    while (scanf("%120s",input)==1) {
        if (mpz_set_str(n,input,16) || mpz_even_p(n) || mpz_sizeinbase(n,2)>256) return 2;
        size_t rescues=0; unsigned hits=0;
        uint64_t begin=ticks(CLOCK_MONOTONIC),cpu=ticks(CLOCK_PROCESS_CPUTIME_ID);
        for (unsigned k=0;k<reps;k++) {
            size_t checked=0;
            if (mode<=9) hits+=primitive_factor(rust,n,mode,d,&checked);
            else hits+=(mont_pm1(d,n,2,native)==1);
            rescues+=checked;
        }
        cpu=ticks(CLOCK_PROCESS_CPUTIME_ID)-cpu;
        uint64_t wall=ticks(CLOCK_MONOTONIC)-begin;
        if (hits && (hits!=reps || mpz_cmp_ui(d,1)<=0 || mpz_cmp(d,n)>=0 || !mpz_divisible_p(n,d))) return 3;
        if (!hits) mpz_set_ui(d,0);
        gmp_printf("%Zx\t%u\t%llu\t%llu\t%llu\t%zu\t%Zx\n",n,hits,
                  (unsigned long long)wall,(unsigned long long)cpu,(unsigned long long)setup,rescues,d);
    }
    if (rust) primitive_clear(rust);
    if (native) free_mont_ecm_plan(native);
    mpz_clears(n,d,NULL);
    return 0;
}
