/* Single-threaded native comparison on certified synthetic balanced semiprimes. */
#include "kmpqs.h"
#include <flint/fmpz.h>
#include <flint/fmpz_factor.h>
#include <flint/ulong_extras.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#ifdef __APPLE__
#include <mach/mach_time.h>
static mach_timebase_info_data_t tb;
#endif

#define DECLARE_KERNEL(name) \
    void *name##_ctx_new(void); \
    void name##_ctx_free(void *); \
    int name##_run(void *, mpz_t, size_t, mpz_t **)
DECLARE_KERNEL(kmpqs1);
DECLARE_KERNEL(kmpqs3);
DECLARE_KERNEL(lp_kmpqs1);
DECLARE_KERNEL(lp_kmpqs3);

typedef struct {
    void *(*create)(void);
    void (*destroy)(void *);
    int (*run)(void *, mpz_t, size_t, mpz_t **);
    void *ctx;
} Kernel;
#define INSTANCE(name) { name##_ctx_new, name##_ctx_free, name##_run, NULL }
static Kernel kernels[2][2] = {
    { INSTANCE(kmpqs1), INSTANCE(kmpqs3) },
    { INSTANCE(lp_kmpqs1), INSTANCE(lp_kmpqs3) }
};
unsigned lp_policy, lp_observed;

enum { METHODS = 12, REPS = 6 };
static uint64_t nanos(clockid_t c)
{
#ifdef __APPLE__
    if (c == CLOCK_MONOTONIC)
        return (uint64_t)(((__uint128_t)mach_absolute_time()*tb.numer)/tb.denom);
#endif
    struct timespec t;
    if (clock_gettime(c,&t)) abort();
    return (uint64_t)t.tv_sec*1000000000u + (uint64_t)t.tv_nsec;
}

typedef struct { unsigned long p,q; unsigned fallback; } Answer;

static Answer complete(mpz_t n, unsigned bits, unsigned method)
{
    Kernel *k = &kernels[method != 0][bits > KMPQS1_MAX_BITS];
    mpz_t *parts = NULL;
    lp_policy = method;
    lp_observed = 0;
    int count = k->run(k->ctx,n,104,&parts);
    Answer a = {0,0,0};
    if (count == 2 && parts && mpz_fits_ulong_p(parts[0]) && mpz_fits_ulong_p(parts[1])) {
        a.p = mpz_get_ui(parts[0]);
        a.q = mpz_get_ui(parts[1]);
    }
    mpz_t product;
    mpz_init_set_ui(product,a.p);
    mpz_mul_ui(product,product,a.q);
    if (mpz_cmp(n,product) || !n_is_prime(a.p) || !n_is_prime(a.q)) {
        fmpz_t original;
        fmpz_factor_t f;
        fmpz_init(original);
        fmpz_set_mpz(original,n);
        fmpz_factor_init(f);
        fmpz_factor(f,original);
        if (f->num != 2 || f->exp[0] != 1 || f->exp[1] != 1) abort();
        a.p = fmpz_get_ui(f->p);
        a.q = fmpz_get_ui(f->p+1);
        a.fallback = 1;
        fmpz_factor_clear(f);
        fmpz_clear(original);
    }
    mpz_clear(product);
    if (a.p > a.q) {
        unsigned long temp = a.p;
        a.p = a.q;
        a.q = temp;
    }
    return a;
}

int main(void)
{
    _Static_assert(sizeof(unsigned long) == 8,"64-bit words required");
#ifdef __APPLE__
    if (mach_timebase_info(&tb) != KERN_SUCCESS || !tb.denom) abort();
#endif
    for (unsigned alt=0; alt<2; ++alt) {
        uint64_t start = nanos(CLOCK_MONOTONIC);
        for (unsigned v=0; v<2; ++v) {
            Kernel *k = &kernels[alt][v];
            k->ctx = k->create();
            if (!k->ctx) abort();
        }
        printf("# context_%s_ns=%" PRIu64 "\n", alt ? "modified" : "stock", nanos(CLOCK_MONOTONIC)-start);
    }
    char line[192], hex[28];
    if (!fgets(line,sizeof(line),stdin)) return 2;
    puts("seed\tid\tbits\tn_hex\tmethod\tk\tfallback\twall_ns\tcpu_ns");
    mpz_t n;
    mpz_init(n);
    unsigned row = 0;
    while (fgets(line,sizeof(line),stdin)) {
        unsigned seed,id,bits;
        unsigned long expected_p,expected_q;
        if (sscanf(line,"%u %u %u %27s %lx %lx",&seed,&id,&bits,hex,&expected_p,&expected_q) != 6 ||
            mpz_set_str(n,hex,16) || bits < 72 || bits > 104 || mpz_sizeinbase(n,2) != bits) abort();
        uint64_t wall[METHODS][REPS], cpu[METHODS][REPS];
        unsigned choices[METHODS], fallback[METHODS];
        for (int rep=-1; rep<REPS; ++rep) {
            for (int slot=0; slot<METHODS; ++slot) {
                int method = ((int)row + 2*rep + (row%2 ? -slot : slot) + 3*METHODS)%METHODS;
                uint64_t w = nanos(CLOCK_MONOTONIC), c = nanos(CLOCK_THREAD_CPUTIME_ID);
                Answer a = complete(n,bits,(unsigned)method);
                c = nanos(CLOCK_THREAD_CPUTIME_ID) - c;
                w = nanos(CLOCK_MONOTONIC) - w;
                if (a.p != expected_p || a.q != expected_q) abort();
                if (rep == -1) {
                    choices[method] = lp_observed;
                    fallback[method] = a.fallback;
                } else {
                    if (choices[method] != lp_observed || fallback[method] != a.fallback) abort();
                    wall[method][rep] = w;
                    cpu[method][rep] = c;
                }
            }
        }
        for (unsigned m=0; m<METHODS; ++m) {
            printf("%u\t%u\t%u\t%s\t%u\t%u\t%u\t",seed,id,bits,hex,m,choices[m],fallback[m]);
            for (unsigned j=0;j<REPS;++j) printf("%s%" PRIu64,j ? "," : "",wall[m][j]);
            putchar('\t');
            for (unsigned j=0;j<REPS;++j) printf("%s%" PRIu64,j ? "," : "",cpu[m][j]);
            putchar('\n');
        }
        ++row;
    }
    for (unsigned alt=0;alt<2;++alt)
        for (unsigned v=0;v<2;++v) kernels[alt][v].destroy(kernels[alt][v].ctx);
    mpz_clear(n);
    return ferror(stdin) || fflush(stdout) || !row;
}
