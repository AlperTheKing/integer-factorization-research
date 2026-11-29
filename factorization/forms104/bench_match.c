/* Post-hoc crossover on the certified two-prime inputs. For each input and
   repetition, condition and time all nine ordered pairs of methods once. */
#include "bench.h"
#include "kmpqs.h"
#include <inttypes.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#ifdef __APPLE__
#include <mach/mach_time.h>
static mach_timebase_info_data_t tb;
#endif

extern int bench_skip_stage;
extern unsigned lp_policy, lp_observed;
int match_actual_kmpqs(kmpqs_ctx_t *,mpz_t,size_t,mpz_t **);
static Word qs_input, rough_input;
static unsigned qs_calls, rough_calls, chosen;
static int status;

int service_kmpqs_factor_ctx(kmpqs_ctx_t *ctx,mpz_t n,size_t bits,mpz_t **parts)
{
    ++qs_calls;
    qs_input=((Word)mpz_getlimbn(n,1)<<64)|mpz_getlimbn(n,0);
    status=match_actual_kmpqs(ctx,n,bits,parts);
    chosen=lp_observed;
    return status;
}

/* Count only the initial rough-primality gates in qs_policy.c and bench.c.
   Their identical word-factor splitting callees remain untouched. */
int match_rough_prime(Word n)
{
    ++rough_calls;
    rough_input=n;
    return ecm_rough_prime(n);
}

static uint64_t now(int cpu)
{
    struct timespec t;
#ifdef __APPLE__
    if (!cpu) return (uint64_t)((Word)mach_absolute_time()*tb.numer/tb.denom);
#endif
    if (clock_gettime(cpu ? CLOCK_THREAD_CPUTIME_ID : CLOCK_MONOTONIC,&t)) abort();
    return UINT64_C(1000000000)*(uint64_t)t.tv_sec+(uint64_t)t.tv_nsec;
}

static uint64_t next(uint64_t *s)
{
    uint64_t z=(*s+=UINT64_C(0x9e3779b97f4a7c15));
    z=(z^(z>>30))*UINT64_C(0xbf58476d1ce4e5b9);
    z=(z^(z>>27))*UINT64_C(0x94d049bb133111eb);
    return z^(z>>31);
}

typedef struct { uint64_t wall,cpu; } Time;
static Time measure(Word n, uint64_t p,uint64_t q,unsigned m)
{
    Factors out={0};
    qs_calls=rough_calls=0;
    chosen=0;
    bench_skip_stage=m==1;
    uint64_t w=now(0),c=now(1);
    service(n,&out,m==0 ? 6 : 10);
    Time t;
    t.cpu=now(1)-c;
    t.wall=now(0)-w;
    if (out.count!=2 || out.exp[0]!=1 || out.exp[1]!=1 ||
        !((out.prime[0]==p && out.prime[1]==q) || (out.prime[1]==p && out.prime[0]==q)) ||
        qs_calls!=1 || qs_input!=n || rough_calls!=1 || rough_input!=n || lp_policy!=1 || !chosen) abort();
    return t;
}

int main(void)
{
#ifdef __APPLE__
    if (mach_timebase_info(&tb)!=KERN_SUCCESS || !tb.denom) abort();
#endif
    service_init();
    char line[192],hex[28];
    mpz_t value;
    mpz_init(value);
    if (!fgets(line,sizeof(line),stdin)) abort();
    puts("seed\tid\tbits\tn_hex\tpreceding\tmethod\tk\tqs_status\twall_ns\tcpu_ns");
    while (fgets(line,sizeof(line),stdin)) {
        unsigned seed,id,bits;
        uint64_t p,q;
        if (sscanf(line,"%u %u %u %27s %" SCNx64 " %" SCNx64,&seed,&id,&bits,hex,&p,&q)!=6 ||
            mpz_set_str(value,hex,16)) abort();
        Word n=word_from_mpz(value);
        if ((Word)p*q!=n || p>=q || n>>104 || bits!=mpz_sizeinbase(value,2)) abort();
        Time samples[9][6];
        uint64_t state=(uint64_t)n^seed;
        (void)measure(n,p,q,0);
        unsigned expected_k=chosen;
        int expected_status=status;
        for (unsigned r=0;r<6;++r) {
            unsigned order[9]={0,1,2,3,4,5,6,7,8};
            for (unsigned j=8;j>0;--j) {
                unsigned k=next(&state)%(j+1),tmp=order[j];
                order[j]=order[k]; order[k]=tmp;
            }
            for (unsigned s=0;s<9;++s) {
                unsigned t=order[s];
                (void)measure(n,p,q,t/3);
                if (chosen!=expected_k || status!=expected_status) abort();
                samples[t][r]=measure(n,p,q,t%3);
                if (chosen!=expected_k || status!=expected_status) abort();
            }
        }
        for (unsigned t=0;t<9;++t) {
            printf("%u\t%u\t%u\t%s\t%u\t%u\t%u\t%d",seed,id,bits,hex,t/3,t%3,chosen,status);
            for (unsigned clock=0;clock<2;++clock) {
                putchar('\t');
                for (unsigned r=0;r<6;++r)
                    printf("%s%" PRIu64,r ? "," : "",clock ? samples[t][r].cpu : samples[t][r].wall);
            }
            putchar('\n');
        }
    }
    mpz_clear(value);
    service_clear();
    return ferror(stdin) || fflush(stdout) || ferror(stdout);
}
