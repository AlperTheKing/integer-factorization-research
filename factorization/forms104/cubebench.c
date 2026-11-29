#include "../batch104/experiment.h"
#include "cube.h"
#include <inttypes.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#ifdef __APPLE__
#include <mach/mach_time.h>
static mach_timebase_info_data_t tb;
#endif

enum { METHODS=6, REPS=6, RADIUS=8 };
static const unsigned bounds[METHODS]={0,32,128,512,128,512};
static unsigned policy, entered, successful_k;
static Word split;
extern unsigned lp_policy;
void service_init(void);
void service_clear(void);

static uint64_t now(int cpu)
{
#ifdef __APPLE__
    if (!cpu) return (uint64_t)((Word)mach_absolute_time()*tb.numer/tb.denom);
#endif
    struct timespec t;
    if (clock_gettime(cpu ? CLOCK_THREAD_CPUTIME_ID : CLOCK_MONOTONIC,&t)) abort();
    return UINT64_C(1000000000)*(uint64_t)t.tv_sec+(uint64_t)t.tv_nsec;
}

void portfolio_rough(Word n,Factors *out,unsigned backend)
{
    if (backend || ++entered!=1 || n<=UINT64_MAX || ecm_rough_prime(n)) abort();
    if (policy) {
        unsigned last=policy<=3 ? 1 : 7;
        for (unsigned k=1;k<=last;k+=2) {
            split=fs_cube(n,k,bounds[policy],RADIUS,NULL);
            if (split) { successful_k=k; break; }
        }
    }
    if (split) {
        if (split<=1 || split>=n || n%split) abort();
        qs_policy_rough(split,out,1);
        qs_policy_rough(n/split,out,1);
    } else qs_policy_composite(n,out,1);
}

typedef struct { uint64_t wall,cpu; } Time;
static Time complete(Word n,uint64_t p,uint64_t q,unsigned method)
{
    Factors out={0};
    policy=method;
    entered=successful_k=0;
    split=0;
    lp_policy=1;
    uint64_t w=now(0), c=now(1);
    batch_factor(&n,&out,1,0,20);
    Time t;
    t.cpu=now(1)-c;
    t.wall=now(0)-w;
    if (out.count!=2 || out.exp[0]!=1 || out.exp[1]!=1 || entered!=1 ||
        !((out.prime[0]==p && out.prime[1]==q) || (out.prime[1]==p && out.prime[0]==q)) ||
        (split && split!=p && split!=q)) abort();
    return t;
}

int main(int argc,char **argv)
{
    if (argc>2 || (argc==2 && strcmp(argv[1],"--probe"))) return 2;
    int probe=argc==2;
#ifdef __APPLE__
    if (mach_timebase_info(&tb)!=KERN_SUCCESS || !tb.denom) abort();
#endif
    service_init();
    if (probe) puts("seed\tid\tbits\tn_hex\tB\tk\tradius\tdivisor_hex\tsquares\tcompositions\tcollisions\tlifts\tdirect\tcoefficients");
    else puts("seed\tid\tbits\tn_hex\tmethod\tB\twinning_k\tdivisor_hex\twall_ns\tcpu_ns");
    char line[192],hex[28];
    if (!fgets(line,sizeof(line),stdin)) return 2;
    mpz_t value;
    mpz_init(value);
    unsigned count=0;
    while (fgets(line,sizeof(line),stdin)) {
        unsigned seed,id,bits;
        uint64_t p,q;
        if (sscanf(line,"%u %u %u %27s %" SCNx64 " %" SCNx64,&seed,&id,&bits,hex,&p,&q)!=6 ||
            mpz_set_str(value,hex,16) || bits!=mpz_sizeinbase(value,2)) abort();
        Word n=word_from_mpz(value);
        if (p>=q || (Word)p*q!=n || n<((Word)1<<71) || n>>104) abort();
        if (probe) {
            for (unsigned m=1;m<=3;++m) for (unsigned k=1;k<=7;k+=2) {
                FsCubeStats stats;
                Word d=fs_cube(n,k,bounds[m],RADIUS,&stats);
                if (d && d!=p && d!=q) abort();
                printf("%u\t%u\t%u\t%s\t%u\t%u\t%u\t%" PRIx64 "\t%u\t%u\t%u\t%u\t%u\t%d,%d,%d,%d\n",
                       seed,id,bits,hex,bounds[m],k,RADIUS,(uint64_t)d,stats.squares,stats.compositions,
                       stats.collisions,stats.lifts,stats.direct,stats.coefficients[0],stats.coefficients[1],
                       stats.coefficients[2],stats.coefficients[3]);
            }
        } else {
            Time samples[METHODS][REPS];
            unsigned ks[METHODS];
            Word factors[METHODS];
            for (int r=-1;r<REPS;++r) for (unsigned slot=0;slot<METHODS;++slot) {
                unsigned start=(id+(r<0 ? METHODS-1 : (unsigned)r))%METHODS;
                unsigned m=(start+(id%2 ? METHODS-slot : slot))%METHODS;
                (void)complete(n,p,q,0);
                Time t=complete(n,p,q,m);
                if (r<0) { ks[m]=successful_k; factors[m]=split; }
                else {
                    if (ks[m]!=successful_k || factors[m]!=split) abort();
                    samples[m][r]=t;
                }
            }
            for (unsigned m=0;m<METHODS;++m) {
                printf("%u\t%u\t%u\t%s\t%u\t%u\t%u\t%" PRIx64,seed,id,bits,hex,m,bounds[m],ks[m],(uint64_t)factors[m]);
                for (unsigned clock=0;clock<2;++clock) {
                    putchar('\t');
                    for (unsigned r=0;r<REPS;++r)
                        printf("%s%" PRIu64,r ? "," : "",clock ? samples[m][r].cpu : samples[m][r].wall);
                }
                putchar('\n');
            }
        }
        ++count;
    }
    mpz_clear(value);
    service_clear();
    return ferror(stdin) || !count || fflush(stdout) || ferror(stdout);
}
