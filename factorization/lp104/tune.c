/* Compile against the unmodified scalar Kleinjung MPQS and its public table API. */
#define _POSIX_C_SOURCE 200809L
#include "kmpqs.h"
#include <flint/fmpz.h>
#include <flint/fmpz_factor.h>
#include <flint/ulong_extras.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#ifdef TUNE_CONFIRM
enum { METHODS = 2, REPS = 6 };
static const char *names[METHODS] = {"stock", "mpqs3-base-length"};
#else
enum { METHODS = 6, REPS = 6 };
static const char *names[METHODS] = {"stock", "base7of8", "length3of4", "base-length", "accept-plus1", "base-length-plus1"};
#endif
typedef unsigned short Row[7];
static Row config[METHODS][2][KMPQS3_NROWS];
typedef struct { uint64_t wall, cpu; } Time;
typedef struct { unsigned long p, q; int status, fallback; } Answer;

static void fail(const char *s)
{
    fprintf(stderr, "%s\n", s);
    exit(1);
}

static uint64_t nanos(clockid_t clock)
{
    struct timespec t;
    if (clock_gettime(clock, &t)) fail("clock unavailable");
    return (uint64_t)t.tv_sec*1000000000 + (uint64_t)t.tv_nsec;
}

static void prepare(void)
{
    for (unsigned v=0; v<2; ++v) {
        int variant = v ? 3 : 1;
        unsigned rows = v ? KMPQS3_NROWS : KMPQS1_NROWS;
        for (unsigned r=0; r<rows; ++r) {
            Row original;
            if (kmpqs_param(variant,r,original,NULL)) fail("parameter read failed");
            for (unsigned m=0; m<METHODS; ++m) {
                unsigned short *x = config[m][v][r];
                memcpy(x,original,sizeof(Row));
                unsigned rule=m;
#ifdef TUNE_CONFIRM
                rule=m && v ? 3 : 0;
#endif
                if (rule==1 || rule==3 || rule==5) x[0] = (7*x[0]+4)/8;
                if (rule==2 || rule==3 || rule==5) x[6] = 256*((3*x[6]+512)/1024);
                if (rule==4 || rule==5) ++x[4];
            }
        }
    }
}

static void configure(unsigned method)
{
    for (unsigned v=0; v<2; ++v) {
        unsigned rows = v ? KMPQS3_NROWS : KMPQS1_NROWS;
        for (unsigned r=0; r<rows; ++r)
            if (kmpqs_param(v ? 3 : 1,r,NULL,config[method][v][r]))
                fail("parameter write failed");
    }
}

/* This experiment covers N=pq, both p,q word primes. Accept an output only
   after reconstructing N and proving p and q; charge the same proof to all methods. */
static int valid(mpz_srcptr n, unsigned long p, unsigned long q)
{
    if (p <= 1 || q <= 1 || !n_is_prime(p) || !n_is_prime(q)) return 0;
    mpz_t product;
    mpz_init_set_ui(product,p);
    mpz_mul_ui(product,product,q);
    int ok = mpz_cmp(product,n) == 0;
    mpz_clear(product);
    return ok;
}

static Answer factor(kmpqs_ctx_t *ctx, mpz_t n)
{
    mpz_t *f = NULL;
    Answer a = {0};
    a.status = kmpqs_factor_ctx(ctx,n,104,&f);
    if (a.status == 2 && f && mpz_fits_ulong_p(f[0]) && mpz_fits_ulong_p(f[1])) {
        a.p = mpz_get_ui(f[0]);
        a.q = mpz_get_ui(f[1]);
    }
    if (!valid(n,a.p,a.q)) {
        fmpz_t input;
        fmpz_factor_t result;
        fmpz_init(input);
        fmpz_set_mpz(input,n);
        fmpz_factor_init(result);
        fmpz_factor(result,input);
        if (result->num != 2 || result->exp[0] != 1 || result->exp[1] != 1 ||
            !fmpz_abs_fits_ui(result->p) || !fmpz_abs_fits_ui(result->p+1))
            fail("exact fallback outside the specified domain");
        a.p = fmpz_get_ui(result->p);
        a.q = fmpz_get_ui(result->p+1);
        fmpz_factor_clear(result);
        fmpz_clear(input);
        if (!valid(n,a.p,a.q)) fail("exact fallback verification failed");
        a.fallback = 1;
    }
    if (a.p>a.q) {
        unsigned long t = a.q;
        a.q=a.p;
        a.p=t;
    }
    return a;
}

int main(void)
{
    _Static_assert(sizeof(unsigned long)==8, "requires 64-bit prime factors");
    flint_set_num_threads(1);
    prepare();
    kmpqs_ctx_t *ctx=kmpqs_ctx_new();
    if (!ctx) fail("could not initialize context");
    mpz_t n;
    mpz_init(n);
    puts("# Wall clock CLOCK_MONOTONIC, CPU clock CLOCK_THREAD_CPUTIME_ID. "
         "Six rotated measurements after one per-method warmup.");
    printf("# FLINT=%s GMP=%s parameter_bytes_per_fixed_policy=%zu harness_parameter_bytes=%zu\n",
           flint_version,gmp_version,(KMPQS1_NROWS+KMPQS3_NROWS)*sizeof(Row),sizeof(config));
    puts("seed\tid\tbits\tn_hex\tp_hex\tq_hex\tmethod\twall_ns\tcpu_ns\tfallback_calls\twarm_fallback\tkernel_status");
    unsigned seed,id,bits;
    char raw[27];
    unsigned long p,q;
    int fields;
    while ((fields=scanf("%u %u %u %26s %lx %lx",&seed,&id,&bits,raw,&p,&q))==6) {
        if (mpz_set_str(n,raw,16) || bits<72 || bits>104 || mpz_sizeinbase(n,2)!=bits ||
            p>=q || !valid(n,p,q)) fail("input certificate failed");
        Time times[METHODS][REPS];
        int fallback[METHODS]={0}, warm_fallback[METHODS]={0}, status[METHODS]={0};
        for (int rep=-1; rep<REPS; ++rep) {
            unsigned start=(id+(rep<0 ? METHODS-1 : (unsigned)rep))%METHODS;
            for (unsigned slot=0; slot<METHODS; ++slot) {
                unsigned m=(start+((id&1) ? METHODS-slot : slot))%METHODS;
                configure(m);
                uint64_t w=nanos(CLOCK_MONOTONIC), c=nanos(CLOCK_THREAD_CPUTIME_ID);
                Answer a=factor(ctx,n);
                uint64_t finish_cpu=nanos(CLOCK_THREAD_CPUTIME_ID), finish_wall=nanos(CLOCK_MONOTONIC);
                if (a.p!=p || a.q!=q) fail("benchmark result differs from independently generated factors");
                if (rep<0) {
                    warm_fallback[m]=a.fallback;
                    status[m]=a.status;
                } else {
                    if (status[m]!=a.status) fail("kernel status varied across repetitions");
                    times[m][rep]=(Time){finish_wall-w,finish_cpu-c};
                    fallback[m]+=a.fallback;
                }
            }
        }
        for (unsigned m=0; m<METHODS; ++m) {
            printf("%u\t%u\t%u\t%s\t%lx\t%lx\t%s",seed,id,bits,raw,p,q,names[m]);
            for (unsigned clock=0; clock<2; ++clock) {
                putchar('\t');
                for (unsigned r=0; r<REPS; ++r)
                    printf("%s%" PRIu64,r ? "," : "",clock ? times[m][r].cpu : times[m][r].wall);
            }
            printf("\t%d\t%d\t%d\n",fallback[m],warm_fallback[m],status[m]);
        }
    }
    if (fields!=EOF || ferror(stdin)) fail("input file read error");
    kmpqs_ctx_free(ctx);
    mpz_clear(n);
    return fflush(stdout)!=0;
}
