#include "../batch104/experiment.h"
#include <flint/ulong_extras.h>
#include <inttypes.h>
#include <math.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#ifdef __APPLE__
#include <mach/mach_time.h>
static mach_timebase_info_data_t timebase;
#endif

enum { CLASSICAL, STOCK, FLINT, PARI, FIRST_STAGE, REPS=4 };
typedef struct {
    uint64_t pairs,terms,gcds,products,saturations,squares,hit_a,hit_b,offset;
    uint64_t convolutions,scratch_bytes;
} Observation;
typedef struct { uint64_t wall,cpu; } Timing;
static unsigned selected,calls;
static Word split;
extern unsigned lp_policy;
void service_init(void);
void service_clear(void);
void moment_service(Word,Factors *,unsigned);

static uint64_t nanos(clockid_t which)
{
#ifdef __APPLE__
    if (which==CLOCK_MONOTONIC)
        return (uint64_t)((Word)mach_absolute_time()*timebase.numer/timebase.denom);
#endif
    struct timespec t;
    if (clock_gettime(which,&t)) abort();
    return UINT64_C(1000000000)*(uint64_t)t.tv_sec+(uint64_t)t.tv_nsec;
}

#ifndef COLLISION_COMPARE_INCLUDE
#define COLLISION_COMPARE_INCLUDE "bench_policies.inc"
#endif
#include COLLISION_COMPARE_INCLUDE

void portfolio_rough(Word n,Factors *out,unsigned submethod)
{
    if (submethod || ++calls!=1) abort();
    if (n<=UINT64_MAX) { ecm_rough(n,out,1); return; }
    if (ecm_rough_prime(n)) { factor_add(out,n,1); return; }
    split=selected>=FIRST_STAGE ? split_stage(n,selected,NULL) : 0;
    if (!split) { qs_policy_composite(n,out,1); return; }
    if (split<2 || split>=n || n%split) abort();
    qs_policy_rough(split,out,1);
    qs_policy_rough(n/split,out,1);
}

static Timing complete(Word n,uint64_t p,uint64_t q,unsigned method)
{
    Factors out={0};
    selected=method; calls=0; split=0;
    uint64_t c=nanos(CLOCK_THREAD_CPUTIME_ID),w=nanos(CLOCK_MONOTONIC);
    if (method>=STOCK && method<=PARI) {
        const unsigned ids[]={0,2,0,1};
        moment_service(n,&out,ids[method]);
    } else {
        lp_policy=1;
        batch_factor(&n,&out,1,0,20);
    }
    Timing t;
    t.wall=nanos(CLOCK_MONOTONIC)-w;
    t.cpu=nanos(CLOCK_THREAD_CPUTIME_ID)-c;
    if ((method==CLASSICAL || method>=FIRST_STAGE) && calls!=1) abort();
    if (out.count!=2 || out.exp[0]!=1 || out.exp[1]!=1 ||
        !((out.prime[0]==p && out.prime[1]==q) || (out.prime[0]==q && out.prime[1]==p)) ||
        (split && split!=p && split!=q)) abort();
    return t;
}

static void measure(Word n,uint64_t p,uint64_t q,unsigned seed,unsigned id,unsigned bits,
                    const char *hex,const char *panel)
{
    Timing times[POLICY_COUNT][REPS];
    Word answers[POLICY_COUNT];
    for (int repeat=-1;repeat<REPS;++repeat) {
        for (unsigned slot=0;slot<POLICY_COUNT;++slot) {
            unsigned method=(id+2*(unsigned)(repeat+1)+(id%2 ? POLICY_COUNT-slot : slot))%POLICY_COUNT;
            (void)complete(n,p,q,CLASSICAL);
            Timing t=complete(n,p,q,method);
            if (repeat<0) answers[method]=split;
            else {
                if (answers[method]!=split) abort();
                times[method][repeat]=t;
            }
        }
    }
    for (unsigned method=0;method<POLICY_COUNT;++method) {
        Observation o={.offset=UINT32_MAX};
        if (method>=FIRST_STAGE && split_stage(n,method,&o)!=answers[method]) abort();
        printf("%u\t%u\t%u\t%s\t%s\t%s\t%" PRIx64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64
               "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64,
               seed,id,bits,hex,panel,policy_names[method],(uint64_t)answers[method],o.pairs,o.terms,o.gcds,
               o.products,o.saturations,o.squares,o.hit_a,o.hit_b,o.offset);
#ifdef COLLISION_EXTRA_STATS
        printf("\t%" PRIu64 "\t%" PRIu64,o.convolutions,o.scratch_bytes);
#endif
        for (unsigned cpu=0;cpu<2;++cpu) {
            putchar('\t');
            for (unsigned j=0;j<REPS;++j)
                printf("%s%" PRIu64,j ? "," : "",cpu ? times[method][j].cpu : times[method][j].wall);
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
    policy_init();
    char line[320],hex[28],panel[20];
    if (!fgets(line,sizeof(line),stdin)) return 2;
    puts("seed\tid\tbits\tn_hex\tpanel\tmethod\tdivisor_hex\tpairs\tterms\tgcds\tproducts\tsaturations\tsquares\thit_a\thit_b\toffset"
#ifdef COLLISION_EXTRA_STATS
         "\tconvolutions\tscratch_bytes"
#endif
         "\twall_ns\tcpu_ns");
    mpz_t z;
    mpz_init(z);
    unsigned count=0;
    while (fgets(line,sizeof(line),stdin)) {
        unsigned seed,id,bits;
        uint64_t p,q;
        if (sscanf(line,"%u %u %u %27s %" SCNx64 " %" SCNx64 " %19s",&seed,&id,&bits,hex,&p,&q,panel)!=7 ||
            mpz_set_str(z,hex,16) || bits<72 || bits>104 || mpz_sizeinbase(z,2)!=bits ||
            p>=q || !n_is_prime(p) || !n_is_prime(q)) abort();
        Word n=word_from_mpz(z);
        if ((Word)p*q!=n) abort();
        measure(n,p,q,seed,id,bits,hex,panel);
        ++count;
    }
    mpz_clear(z);
    service_clear();
    return !count || ferror(stdin) || fflush(stdout) || ferror(stdout);
}
