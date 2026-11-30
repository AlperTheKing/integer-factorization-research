#include "kmpqs.h"
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

unsigned lp_policy = 1, lp_observed, tile_active;
uint64_t tile_builds, tile_bytes, tile_polys;

#define DECLARE(prefix) \
    void *prefix##_ctx_new(void); \
    void prefix##_ctx_free(void *); \
    int prefix##_run(void *,mpz_t,size_t,mpz_t **)
DECLARE(kmpqs1); DECLARE(kmpqs3);
DECLARE(classic_kmpqs1); DECLARE(classic_kmpqs3);
DECLARE(cache_kmpqs1); DECLARE(cache_kmpqs3);

struct kernel {
    void *(*create)(void);
    void (*destroy)(void *);
    int (*run)(void *,mpz_t,size_t,mpz_t **);
    void *context;
};
#define K(prefix) {prefix##_ctx_new,prefix##_ctx_free,prefix##_run,NULL}
enum { METHODS=4, REPS=12 };
static struct kernel kernels[METHODS][2] = {
    {K(kmpqs1),K(kmpqs3)}, {K(classic_kmpqs1),K(classic_kmpqs3)},
    {K(cache_kmpqs1),K(cache_kmpqs3)}, {K(cache_kmpqs1),K(cache_kmpqs3)}
};
static const char *names[METHODS] = {"stock","classical","disabled","cached"};

static uint64_t now(clockid_t clock)
{
    struct timespec ts;
    if (clock_gettime(clock,&ts)) abort();
    return (uint64_t)ts.tv_sec*UINT64_C(1000000000) + (uint64_t)ts.tv_nsec;
}

static void run(mpz_t n, unsigned width, int method, unsigned long p, unsigned long q)
{
    struct kernel *kernel = &kernels[method][width>96];
    mpz_t *parts = NULL;
    tile_active = method==3;
    int count = kernel->run(kernel->context,n,104,&parts);
    if (count!=2 || !parts ||
        !((mpz_cmp_ui(parts[0],p)==0 && mpz_cmp_ui(parts[1],q)==0) ||
          (mpz_cmp_ui(parts[1],p)==0 && mpz_cmp_ui(parts[0],q)==0))) abort();
}

static void samples(uint64_t *t)
{
    for (int j=0; j<REPS; ++j) printf("%s%" PRIu64,j ? "," : "",t[j]);
}

int main(void)
{
    _Static_assert(sizeof(unsigned long)==8,"requires 64-bit unsigned long");
    for (int m=0;m<METHODS;++m) for(int v=0;v<2;++v) {
        kernels[m][v].context = kernels[m][v].create();
        if (!kernels[m][v].context) abort();
    }
    char line[256], hex[32];
    if (!fgets(line,sizeof(line),stdin)) return 2;
    mpz_t n, product;
    mpz_inits(n,product,NULL);
    unsigned row=0;
#ifdef NATIVE_QA
    puts("seed\tid\tbits\tpolynomials\tbuilds\tcompared_bytes");
#else
    puts("seed\tid\tbits\tmethod\twall_ns\tcpu_ns");
#endif
    while (fgets(line,sizeof(line),stdin)) {
        unsigned seed,id,bits;
        unsigned long p,q;
        if (sscanf(line,"%u %u %u %31s %lx %lx",&seed,&id,&bits,hex,&p,&q)!=6 ||
            mpz_set_str(n,hex,16) || bits<72 || bits>104 || mpz_sizeinbase(n,2)!=bits) abort();
        mpz_set_ui(product,p);
        mpz_mul_ui(product,product,q);
        if (mpz_cmp(product,n)!=0) abort();
#ifdef NATIVE_QA
        tile_builds=tile_polys=tile_bytes=0;
        run(n,bits,3,p,q);
        printf("%u\t%u\t%u\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\n",
               seed,id,bits,tile_polys,tile_builds,tile_bytes);
#else
        uint64_t wall[METHODS][REPS], cpu[METHODS][REPS];
        for (int slot=0;slot<METHODS;++slot) run(n,bits,(row+slot)%METHODS,p,q);
        for (int rep=0;rep<REPS;++rep) for (int slot=0;slot<METHODS;++slot) {
            int order=(rep/4+row)%2 ? METHODS-1-slot : slot;
            int m=(row+rep+order)%METHODS;
            uint64_t w=now(CLOCK_MONOTONIC), c=now(CLOCK_THREAD_CPUTIME_ID);
            run(n,bits,m,p,q);
            cpu[m][rep]=now(CLOCK_THREAD_CPUTIME_ID)-c;
            wall[m][rep]=now(CLOCK_MONOTONIC)-w;
        }
        for (int m=0;m<METHODS;++m) {
            printf("%u\t%u\t%u\t%s\t",seed,id,bits,names[m]);
            samples(wall[m]); putchar('\t'); samples(cpu[m]); putchar('\n');
        }
#endif
        ++row;
    }
    mpz_clears(n,product,NULL);
    for (int m=0;m<METHODS;++m) for(int v=0;v<2;++v)
        kernels[m][v].destroy(kernels[m][v].context);
    return row ? 0 : 2;
}
