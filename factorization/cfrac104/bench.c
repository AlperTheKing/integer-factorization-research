/* Conditioned, complete factorizations of independently certified synthetic products. */
#include "../batch104/experiment.h"
#include "stage.h"
#include <flint/ulong_extras.h>
#include <inttypes.h>
#include <stdio.h>
#include <time.h>
#ifdef __APPLE__
#include <mach/mach_time.h>
static mach_timebase_info_data_t timebase;
#endif

typedef struct { unsigned bound, limit, mode; } Policy;
enum { CONTROL, FLINT_REF, PARI_REF, STOCK, WIDTH, FIRST_CFRAC, METHODS=12, REPS=6 };
#ifdef CFRAC_NORM_PANEL
#include "norm_panel.h"
static const Policy options[METHODS] = { CF_POLICY_LIST };
#else
static const Policy options[METHODS] = {
    [FIRST_CFRAC]={127,256,0}, {127,2048,0}, {127,2048,1}, {127,2048,2},
    {251,8192,0}, {251,8192,1}, {251,8192,2}
};
#endif
static unsigned method, calls;
static Word stage_factor;
extern unsigned lp_policy;
void service_init(void);
void service_clear(void);
void moment_service(Word, Factors *, unsigned);

static uint64_t nanos(clockid_t clock)
{
#ifdef __APPLE__
    if (clock==CLOCK_MONOTONIC)
        return (uint64_t)((Word)mach_absolute_time()*timebase.numer/timebase.denom);
#endif
    struct timespec t;
    if (clock_gettime(clock,&t)) abort();
    return UINT64_C(1000000000)*(uint64_t)t.tv_sec+(uint64_t)t.tv_nsec;
}

void portfolio_rough(Word n, Factors *out, unsigned submethod)
{
    if (submethod || ++calls!=1) abort();
    if (n<=UINT64_MAX) { ecm_rough(n,out,1); return; }
    if (ecm_rough_prime(n)) { factor_add(out,n,1); return; }
    if (method>=FIRST_CFRAC) {
        Policy option=options[method];
        stage_factor=cf_split(n,option.bound,option.limit,option.mode,NULL);
    }
    if (!stage_factor) { qs_policy_composite(n,out,1); return; }
    if (stage_factor<2 || stage_factor>=n || n%stage_factor) abort();
    qs_policy_rough(stage_factor,out,1);
    qs_policy_rough(n/stage_factor,out,1);
}

typedef struct { uint64_t wall,cpu; } Time;

static Time complete(Word n, uint64_t p, uint64_t q, unsigned policy)
{
    method=policy;
    stage_factor=0;
    calls=0;
    Factors out={0};
    uint64_t wall=nanos(CLOCK_MONOTONIC), cpu=nanos(CLOCK_THREAD_CPUTIME_ID);
    if (policy>CONTROL && policy<FIRST_CFRAC) {
        const unsigned standard[]={0,0,1,2,10};
        moment_service(n,&out,standard[policy]);
    } else {
        lp_policy=1;
        batch_factor(&n,&out,1,0,20);
    }
    Time t;
    t.cpu=nanos(CLOCK_THREAD_CPUTIME_ID)-cpu;
    t.wall=nanos(CLOCK_MONOTONIC)-wall;
    if ((policy==CONTROL || policy>=FIRST_CFRAC) && calls!=1) abort();
    if (out.count!=2 || out.exp[0]!=1 || out.exp[1]!=1 ||
        !((out.prime[0]==p && out.prime[1]==q) || (out.prime[0]==q && out.prime[1]==p)) ||
        (stage_factor && stage_factor!=p && stage_factor!=q)) abort();
    return t;
}

static void benchmark(Word n, uint64_t p, uint64_t q, unsigned seed, unsigned id,
                      unsigned bits, const char *hex)
{
    Time times[METHODS][REPS];
    Word split[METHODS]={0};
    for (int rep=-1; rep<REPS; ++rep) {
        for (unsigned slot=0; slot<METHODS; ++slot) {
            unsigned offset=id+2*(unsigned)(rep+1);
            unsigned m=(offset+(id%2 ? METHODS-slot : slot))%METHODS;
            (void)complete(n,p,q,CONTROL);
            Time t=complete(n,p,q,m);
            if (rep<0) split[m]=stage_factor;
            else {
                if (split[m]!=stage_factor) abort();
                times[m][rep]=t;
            }
        }
    }
    for (unsigned m=0;m<METHODS;++m) {
        Policy o=options[m];
        CfStats s={0};
        if (m>=FIRST_CFRAC && cf_split(n,o.bound,o.limit,o.mode,&s)!=split[m]) abort();
        printf("%u\t%u\t%u\t%s\t%u\t%u\t%u\t%u\t%u\t%u\t%" PRIx64
               "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64
               "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64,
               seed,id,bits,hex,m,o.bound,o.limit,o.mode,s.k[0],s.k[1],(uint64_t)split[m],
               s.steps,s.smooth,s.partials,s.paired,s.dependencies,s.cross_pairs,s.cross_dependencies);
        for (int clock=0;clock<2;++clock) {
            putchar('\t');
            for (unsigned r=0;r<REPS;++r)
                printf("%s%" PRIu64,r ? "," : "",clock ? times[m][r].cpu : times[m][r].wall);
        }
        putchar('\n');
    }
}

int main(void)
{
#ifdef __APPLE__
    if (mach_timebase_info(&timebase)!=KERN_SUCCESS || !timebase.denom) abort();
#endif
    service_init();
#ifdef CFRAC_NORM_PANEL
    norm_panel_open();
#endif
    char line[256],hex[28];
    if (!fgets(line,sizeof(line),stdin)) return 2;
    puts("seed\tid\tbits\tn_hex\tmethod\tbound\tlimit\tmode\tk0\tk1\tdivisor_hex\tsteps\tsmooth\tpartials\tpaired\tdependencies\tcross_pairs\tcross_dependencies\twall_ns\tcpu_ns");
    mpz_t value;
    mpz_init(value);
    unsigned count=0;
    while (fgets(line,sizeof(line),stdin)) {
        unsigned seed,id,bits;
        uint64_t p,q;
        if (sscanf(line,"%u %u %u %27s %" SCNx64 " %" SCNx64,&seed,&id,&bits,hex,&p,&q)!=6 ||
            mpz_set_str(value,hex,16) || bits<72 || bits>104 || mpz_sizeinbase(value,2)!=bits ||
            p>=q || !n_is_prime(p) || !n_is_prime(q)) abort();
        Word n=word_from_mpz(value);
        if ((Word)p*q!=n) abort();
        benchmark(n,p,q,seed,id,bits,hex);
        ++count;
    }
    mpz_clear(value);
#ifdef CFRAC_NORM_PANEL
    norm_panel_close();
#endif
    service_clear();
    return ferror(stdin) || !count || fflush(stdout) || ferror(stdout);
}
