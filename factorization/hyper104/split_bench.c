/* Single-thread N-only bridge for the bounded factor-sum searches. */
#define _POSIX_C_SOURCE 200809L
#include <inttypes.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#ifdef __APPLE__
#include <mach/mach_time.h>
static mach_timebase_info_data_t timebase;
#endif
#include <tifa_factor.h>
#include <flint/fmpz.h>
#include <flint/fmpz_factor.h>
#include <flint/ulong_extras.h>
#include "bsgs.h"
#include "stage.h"

extern int split_factor(uint64_t hi,uint64_t lo,unsigned bits,unsigned variant,uint64_t *factor);
extern size_t split_prepare(unsigned variant);

typedef __uint128_t Word;
enum Arm { DIRECT, ASC, BSGS, RUST_ONE, RUST_TWO, RUST_COMBINED, RUST_ONE_BEST, RUST_SPLIT_BEST };
static const char *names[]={"tifa","ascending","bsgs","rust_one","rust_two","rust_combined","rust_one_best","rust_split_best"};

static uint64_t ns(clockid_t clock)
{
#ifdef __APPLE__
    if (clock==CLOCK_MONOTONIC)
        return (uint64_t)((Word)mach_absolute_time()*timebase.numer/timebase.denom);
#endif
    struct timespec t;
    if (clock_gettime(clock,&t)) abort();
    return (uint64_t)t.tv_sec*1000000000 + (uint64_t)t.tv_nsec;
}

static size_t prepare(enum Arm arm)
{
    if (arm==ASC) return hyper_init();
    if (arm==BSGS) return bsgs_init();
    if (arm>=RUST_ONE) return split_prepare(arm-RUST_ONE);
    return 0;
}

static uint64_t search(enum Arm arm,Word n)
{
    if (arm==ASC) return (uint64_t)hyper_split(n,1,1u<<16,HYPER_STRIDE_MASK,NULL);
    if (arm==BSGS) return (uint64_t)bsgs_split(n,1u<<24,1,NULL);
    if (arm>=RUST_ONE) {
        uint64_t d=0;
        int found=split_factor((uint64_t)(n>>64),(uint64_t)n,24,arm-RUST_ONE,&d);
        if (found!=0 && found!=1) abort();
        if (found && d<=1) abort();
        return found ? d : 0;
    }
    return 0;
}

static int valid(Word n,uint64_t p,uint64_t q)
{
    return p>1 && q>1 && p!=q && (Word)p*q==n && n_is_prime(p) && n_is_prime(q);
}

static int complete(const mpz_t n,uint64_t *p,uint64_t *q,Word words)
{
    const tifa_options_t opt={.threads=1,.hint=TIFA_FACTOR_BALANCED};
    mpz_array_t *parts=alloc_mpz_array(8);
    uint32_array_t *powers=alloc_uint32_array(8);
    ecode_t e=tifa_factor(parts,powers,n,FIND_COMPLETE_FACTORIZATION,&opt);
    int ok=e==COMPLETE_FACTORIZATION_FOUND && parts->length==2 && powers->length==2 &&
           powers->data[0]==1 && powers->data[1]==1 && mpz_fits_ulong_p(parts->data[0]) &&
           mpz_fits_ulong_p(parts->data[1]);
    if (ok) {
        *p=mpz_get_ui(parts->data[0]); *q=mpz_get_ui(parts->data[1]);
        ok=valid(words,*p,*q);
    }
    free_mpz_array(parts);
    free_uint32_array(powers);
    if (ok) return 0;
    fmpz_t f;
    fmpz_factor_t factors;
    fmpz_init(f); fmpz_set_mpz(f,n); fmpz_factor_init(factors);
    fmpz_factor(factors,f);
    if (factors->num!=2 || factors->exp[0]!=1 || factors->exp[1]!=1 ||
        !fmpz_abs_fits_ui(factors->p) || !fmpz_abs_fits_ui(factors->p+1)) abort();
    *p=fmpz_get_ui(factors->p); *q=fmpz_get_ui(factors->p+1);
    if (!valid(words,*p,*q)) abort();
    fmpz_factor_clear(factors); fmpz_clear(f);
    return 1;
}

static void solve(enum Arm arm,const char *hex,int emit)
{
    mpz_t n;
    mpz_init(n);
    if (!*hex || strlen(hex)>26 || mpz_set_str(n,hex,16) || !mpz_odd_p(n) ||
        mpz_sizeinbase(n,2)<72 || mpz_sizeinbase(n,2)>104) abort();
    Word words=((Word)mpz_getlimbn(n,1)<<64)|mpz_getlimbn(n,0);
    uint64_t cpu=ns(CLOCK_THREAD_CPUTIME_ID),wall=ns(CLOCK_MONOTONIC);
    uint64_t p=search(arm,words),q=0;
    int hit=p!=0, emergency=0;
    if (hit) {
        if (words%p || words/p>UINT64_MAX) abort();
        q=(uint64_t)(words/p);
        if (!valid(words,p,q)) abort();
    } else {
        emergency=complete(n,&p,&q,words);
    }
    if (p>q) { uint64_t tmp=p; p=q; q=tmp; }
    wall=ns(CLOCK_MONOTONIC)-wall; cpu=ns(CLOCK_THREAD_CPUTIME_ID)-cpu;
    if (emit) printf("%s\t%" PRIx64 "\t%" PRIx64 "\t%d\t%d\t%" PRIu64 "\t%" PRIu64 "\n",hex,p,q,hit,emergency,wall,cpu);
    mpz_clear(n);
}

int main(int argc,char **argv)
{
    _Static_assert(ULONG_MAX==UINT64_MAX && GMP_NUMB_BITS==64,"64-bit limbs required");
    if (argc!=3 || (strcmp(argv[2],"cold") && strcmp(argv[2],"warm"))) return 2;
    unsigned a=0;
    while (a<sizeof(names)/sizeof(*names) && strcmp(argv[1],names[a])) ++a;
    if (a==sizeof(names)/sizeof(*names)) return 2;
#ifdef __APPLE__
    if (mach_timebase_info(&timebase)!=KERN_SUCCESS || !timebase.denom) abort();
#endif
    flint_set_num_threads(1);
    uint64_t cpu=ns(CLOCK_THREAD_CPUTIME_ID),wall=ns(CLOCK_MONOTONIC);
    size_t bytes=prepare(a);
    wall=ns(CLOCK_MONOTONIC)-wall; cpu=ns(CLOCK_THREAD_CPUTIME_ID)-cpu;
    printf("setup\t%zu\t%" PRIu64 "\t%" PRIu64 "\n",bytes,wall,cpu);
    /* Published ordinary warm-up, outside both windows. */
    if (!strcmp(argv[2],"warm")) solve(a,"1399051840461404ccb",0);
    char hex[64];
    while (fgets(hex,sizeof(hex),stdin)) {
        hex[strcspn(hex,"\r\n")]=0;
        solve(a,hex,1);
    }
    return ferror(stdin) || fflush(stdout);
}
