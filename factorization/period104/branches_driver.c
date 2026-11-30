/* Run one complete factorization per input using a single selected engine. */
#define main unused_multiplier_driver
#include "../lp104/multiplier.c"
#undef main
#include <string.h>

DECLARE_KERNEL(period_kmpqs1);
DECLARE_KERNEL(period_kmpqs3);
unsigned period_cap;
#ifdef PERIOD_AUDIT
uint64_t period_polys, period_bytes, period_bundled, period_used;
#endif

int main(int argc, char **argv)
{
    if (argc != 2) return 2;
    const char *mode = argv[1];
    if (strcmp(mode, "classic")) {
        if (!strcmp(mode,"1024")) period_cap=1024;
        else if (!strcmp(mode,"4096")) period_cap=4096;
        else if (!strcmp(mode,"32768")) period_cap=32768;
        else if (strcmp(mode,"disabled")) return 2;
        kernels[1][0]=(Kernel)INSTANCE(period_kmpqs1);
        kernels[1][1]=(Kernel)INSTANCE(period_kmpqs3);
    }
    flint_set_num_threads(1);
#ifdef __APPLE__
    if (mach_timebase_info(&tb) != KERN_SUCCESS || !tb.denom) abort();
#endif
    for (unsigned i=0;i<2;++i)
        if (!(kernels[1][i].ctx=kernels[1][i].create())) abort();
    char line[256], hex[28];
    if (!fgets(line,sizeof(line),stdin)) return 2;
    fputs("seed\tid\tbits\tn_hex\tp_hex\tq_hex\tmethod\tfallback\twall_ns\tcpu_ns",stdout);
#ifdef PERIOD_AUDIT
    fputs("\tpolys\tbytes\tpoly_with_bundle\tbundled_primes",stdout);
#endif
    putchar('\n');
    mpz_t n;
    mpz_init(n);
    unsigned seen=0;
    while (fgets(line,sizeof(line),stdin)) {
        unsigned seed,id,bits;
        unsigned long p,q;
        if (sscanf(line,"%u %u %u %27s %lx %lx",&seed,&id,&bits,hex,&p,&q)!=6 ||
            mpz_set_str(n,hex,16) || mpz_sizeinbase(n,2)!=bits || bits<72 || bits>104) abort();
#ifdef PERIOD_AUDIT
        period_polys=period_bytes=period_bundled=period_used=0;
#endif
        uint64_t c=nanos(CLOCK_THREAD_CPUTIME_ID), w=nanos(CLOCK_MONOTONIC);
        Answer answer=complete(n,bits,1);
        uint64_t wall=nanos(CLOCK_MONOTONIC)-w, cpu=nanos(CLOCK_THREAD_CPUTIME_ID)-c;
        if (answer.p!=p || answer.q!=q || p>=q) abort();
        printf("%u\t%u\t%u\t%s\t%lx\t%lx\t%s\t%u\t%" PRIu64 "\t%" PRIu64,
               seed,id,bits,hex,answer.p,answer.q,mode,answer.fallback,wall,cpu);
#ifdef PERIOD_AUDIT
        printf("\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64,
               period_polys,period_bytes,period_used,period_bundled);
#endif
        putchar('\n');
        ++seen;
    }
    for (unsigned i=0;i<2;++i) kernels[1][i].destroy(kernels[1][i].ctx);
    mpz_clear(n);
    return !seen || ferror(stdin) || fflush(stdout);
}
