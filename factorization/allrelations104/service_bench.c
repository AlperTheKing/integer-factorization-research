#define main old_multiplier_main
#include "../lp104/multiplier.c"
#undef main
#include "service.h"
#include <string.h>

DECLARE_KERNEL(sr_kmpqs1);
DECLARE_KERNEL(sr_kmpqs3);
enum { M_COUNT=8 };
static const char *names[]={"stock","classic","disabled","online","single4","double4","single16","double16"};
static Kernel policy[M_COUNT][2];
static const Kernel altered[]={INSTANCE(sr_kmpqs1),INSTANCE(sr_kmpqs3)};

typedef struct { uint64_t w,c; Answer a; unsigned k; ServiceStats stats; } Result;

static Result run(unsigned m,mpz_t n,unsigned bits)
{
    Result r={0};
    unsigned klass=m?1:0,width=bits>KMPQS1_MAX_BITS;
    kernels[klass][width]=policy[m][width];
    fb_enabled=m>=3;
    service_cap=m>=6 ? 16 : m>=4 ? 4 : 0;
    service_degree=(m==5 || m==7) ? 2 : 1;
    service_stats=(ServiceStats){0};
    fb_divisor=0;
    r.c=nanos(CLOCK_THREAD_CPUTIME_ID); r.w=nanos(CLOCK_MONOTONIC);
    r.a=complete(n,bits,klass);
    if (fb_enabled) service_end();
    r.w=nanos(CLOCK_MONOTONIC)-r.w; r.c=nanos(CLOCK_THREAD_CPUTIME_ID)-r.c;
    r.k=m ? lp_observed : 0;
    r.stats=service_stats;
    return r;
}

int main(int argc,char **argv)
{
    int once=argc==3 && !strcmp(argv[1],"--once");
    unsigned only=once ? (unsigned)strtoul(argv[2],NULL,10) : 0;
    if (only>=M_COUNT || (argc!=1 && !once)) return 2;
    _Static_assert(sizeof(uint64_t)==sizeof(unsigned long),"64-bit ABI");
#ifdef __APPLE__
    if (mach_timebase_info(&tb)!=KERN_SUCCESS || !tb.denom) abort();
#endif
    flint_set_num_threads(1);
    for (unsigned m=0;m<M_COUNT;++m) for (unsigned j=0;j<2;++j) {
        policy[m][j]=m<2 ? kernels[m][j] : altered[j];
        policy[m][j].ctx=policy[m][j].create();
        if (!policy[m][j].ctx) abort();
    }
    char line[192],hex[28];
    if (!fgets(line,sizeof(line),stdin)) return 2;
    printf("seed\tid\tbits\tn_hex\tmethod\trep\torder\tk\tp_hex\tq_hex\tfallback\tattempts\tpolys\tvisits\tinspected\twide\tone\ttwo\tsquare\tnative\tonline\twall_ns\tcpu_ns\n");
    mpz_t n,warm[2];
    mpz_init(n);
    /* Two distinct archived public products, respectively 80 and 104 bits. */
    mpz_init_set_str(warm[0],"a7141673992067ce071d",16);
    mpz_init_set_str(warm[1],"b3237d9c216fea97f37a948025",16);
    if (!once) for (unsigned m=0;m<M_COUNT;++m) for (unsigned j=0;j<2;++j)
        (void)run(m,warm[j],mpz_sizeinbase(warm[j],2));
    unsigned row=0;
    while(fgets(line,sizeof(line),stdin)) {
        unsigned seed,id,bits;
        unsigned long p,q;
        if (sscanf(line,"%u %u %u %27s %lx %lx",&seed,&id,&bits,hex,&p,&q)!=6 ||
            mpz_set_str(n,hex,16) || bits!=mpz_sizeinbase(n,2) || bits<72 || bits>104 ||
            p>=q || !n_is_prime(p) || !n_is_prime(q)) abort();
        if ((FusedWord)p*q!=((FusedWord)mpz_getlimbn(n,1)<<64 | mpz_getlimbn(n,0))) abort();
        unsigned rep_count=once ? 1 : 8;
        for(unsigned rep=0;rep<rep_count;++rep) {
            for(unsigned slot=0;slot<(once ? 1u : M_COUNT);++slot) {
                unsigned m=once ? only : (row+rep+(row%2 ? M_COUNT-slot : slot))%M_COUNT;
                Result r=run(m,n,bits);
                if (r.a.p!=p || r.a.q!=q) abort();
                ServiceStats s=r.stats;
                printf("%u\t%u\t%u\t%s\t%s\t%u\t%u\t%u\t%lx\t%lx\t%u\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\n",
                     seed,id,bits,hex,names[m],rep,slot,r.k,p,q,r.a.fallback,s.attempts,s.polys,s.visits,
                     s.inspected,s.wide,s.one,s.two,s.square,s.native,s.online,r.w,r.c);
            }
        }
        ++row;
    }
    for(unsigned m=0;m<M_COUNT;++m) for(unsigned j=0;j<2;++j)
        policy[m][j].destroy(policy[m][j].ctx);
    mpz_clears(n,warm[0],warm[1],NULL);
    return !row || fflush(stdout) || ferror(stdin);
}
