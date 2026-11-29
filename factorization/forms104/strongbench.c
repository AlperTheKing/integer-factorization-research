/* Full end-to-end trial of frozen stronger class-group attempts on both balanced cohorts. */
#include "../batch104/experiment.h"
#include "strong.h"
#include <flint/ulong_extras.h>
#include <inttypes.h>
#include <stdio.h>
#include <time.h>
#ifdef __APPLE__
#include <mach/mach_time.h>
static mach_timebase_info_data_t tb;
#endif

enum { METHODS=15, REPS=6 };
static unsigned policy, entered, split_k;
static Word split;
extern unsigned lp_policy;
void service_init(void);
void service_clear(void);
void moment_service(Word,Factors *,unsigned);

static uint64_t ns(clockid_t clock)
{
#ifdef __APPLE__
    if (clock==CLOCK_MONOTONIC)
        return (uint64_t)(((__uint128_t)mach_absolute_time()*tb.numer)/tb.denom);
#endif
    struct timespec t;
    if (clock_gettime(clock,&t)) abort();
    return (uint64_t)t.tv_sec*1000000000u+(uint64_t)t.tv_nsec;
}

void portfolio_rough(Word n,Factors *out,unsigned unused)
{
    if (unused || ++entered!=1) abort();
    if (n<=UINT64_MAX) { ecm_rough(n,out,1); return; }
    if (ecm_rough_prime(n)) { factor_add(out,n,1); return; }
    if (policy>1) {
        unsigned path=policy-2;
        unsigned lo=path<4 ? 128:512, hi=(path>=4 && path<8) ? 0:65536;
        unsigned first=policy==14 ? 1:1+2*(path%4);
        unsigned last=policy==14 ? 7:first;
        for (unsigned k=first;k<=last;k+=2) {
            split=fs_strong(n,k,0,lo,hi,NULL);
            if (split) {split_k=k;break;}
        }
    }
    if (split) {
        if (split<=1 || split>=n || n%split) abort();
        qs_policy_rough(split,out,1);
        qs_policy_rough(n/split,out,1);
    } else qs_policy_composite(n,out,1);
}

static void factor(Word n,Factors *out,unsigned method)
{
    policy=method;
    entered=split_k=0;
    split=0;
    if (!method) { moment_service(n,out,7); return; }
    lp_policy=1;
    out->count=0;
    batch_factor(&n,out,1,0,20);
    if (!entered) abort();
}

int main(void)
{
#ifdef __APPLE__
    if (mach_timebase_info(&tb)!=KERN_SUCCESS || !tb.denom) abort();
#endif
    service_init();
    char line[192],hex[28];
    if (!fgets(line,sizeof(line),stdin)) return 2;
    puts("seed\tid\tbits\tn_hex\tmethod\tB1\tB2\tk\tsplit_k\tdivisor_hex\twall_ns\tcpu_ns");
    unsigned count=0;
    mpz_t num;
    mpz_init(num);
    while (fgets(line,sizeof(line),stdin)) {
        unsigned seed,id,bits;
        unsigned long p,q;
        if (sscanf(line,"%u %u %u %27s %lx %lx",&seed,&id,&bits,hex,&p,&q)!=6 ||
            mpz_set_str(num,hex,16) || !n_is_prime(p) || !n_is_prime(q) || p==q) abort();
        Word n=word_from_mpz(num);
        if ((Word)p*q!=n || bits!=mpz_sizeinbase(num,2)) abort();
        uint64_t wall[METHODS][REPS],cpu[METHODS][REPS],divisor[METHODS];
        unsigned used[METHODS];
        for (int r=-1;r<REPS;++r) {
            for (unsigned slot=0;slot<METHODS;++slot) {
                unsigned m=(count+2*(unsigned)(r+1)+(id%2 ? METHODS-slot:slot))%METHODS;
                Factors out={0};
                uint64_t w=ns(CLOCK_MONOTONIC),c=ns(CLOCK_THREAD_CPUTIME_ID);
                factor(n,&out,m);
                c=ns(CLOCK_THREAD_CPUTIME_ID)-c;
                w=ns(CLOCK_MONOTONIC)-w;
                if (out.count!=2 || out.exp[0]!=1 || out.exp[1]!=1 ||
                    !((out.prime[0]==p && out.prime[1]==q) || (out.prime[0]==q && out.prime[1]==p)) ||
                    (split && split!=p && split!=q)) abort();
                if (r<0) { divisor[m]=(uint64_t)split; used[m]=split_k; }
                else {
                    if (divisor[m]!=split || used[m]!=split_k) abort();
                    wall[m][r]=w;
                    cpu[m][r]=c;
                }
            }
        }
        for (unsigned m=0;m<METHODS;++m) {
            unsigned lo=m<2 ? 0 : m<6 ? 128:512;
            unsigned hi=m<2 || (m>=6 && m<10) ? 0:65536;
            unsigned k=m<2 || m==14 ? 0:1+2*((m-2)%4);
            printf("%u\t%u\t%u\t%s\t%u\t%u\t%u\t%u\t%u\t%" PRIx64 "\t",
                   seed,id,bits,hex,m,lo,hi,k,used[m],divisor[m]);
            for (unsigned j=0;j<REPS;++j) printf("%s%" PRIu64,j ? "," : "",wall[m][j]);
            putchar('\t');
            for (unsigned j=0;j<REPS;++j) printf("%s%" PRIu64,j ? "," : "",cpu[m][j]);
            putchar('\n');
        }
        ++count;
    }
    mpz_clear(num);
    service_clear();
    return ferror(stdin) || !count || fflush(stdout);
}
