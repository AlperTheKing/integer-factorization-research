/* Reuse the exact full-factorization entry points from the 198-product multiplier study. */
#define main original_multiplier_driver
#include "../lp104/multiplier.c"
#undef main
#include <math.h>
#include <string.h>

typedef unsigned __int128 Wide;
typedef struct { uint64_t p,q,sum; } State;
static const unsigned budgets[]={64,256,1024,4096,16384};
_Static_assert(METHODS==12 && REPS==6,"expected two references and ten recurrence policies");

static __attribute__((noinline)) State prefix(Wide d, unsigned half, unsigned steps)
{
    __asm__ __volatile__("" ::: "memory");
    uint64_t root=(uint64_t)sqrt((double)d);
    while ((Wide)root*root>d) --root;
    while ((Wide)(root+1)*(root+1)<=d) ++root;
    uint64_t q0=1+half;
    uint64_t p=((root+half)/q0)*q0-half;
    uint64_t q=(uint64_t)((d-(Wide)p*p)/q0);
    uint64_t sum=q;
    for (unsigned j=1;j<steps;++j) {
        uint64_t h=(root+p)/q;
        uint64_t next_p=h*q-p;
        uint64_t next_q=(uint64_t)((__int128)q0+(__int128)h*((__int128)p-next_p));
        q0=q;
        q=next_q;
        p=next_p;
        sum+=q;
    }
    return (State){p,q,sum};
}

static int same(State a,State b)
{
    return a.p==b.p && a.q==b.q && a.sum==b.sum;
}

int main(int argc,char **argv)
{
    if (argc!=1 && (argc!=2 || strcmp(argv[1],"--stock-only"))) return 2;
    unsigned stock_only=argc==2;
#ifdef __APPLE__
    if (mach_timebase_info(&tb)!=KERN_SUCCESS || !tb.denom) abort();
#endif
    flint_set_num_threads(1);
    for (unsigned a=0;a<2;++a) for (unsigned v=0;v<2;++v) {
        kernels[a][v].ctx=kernels[a][v].create();
        if (!kernels[a][v].ctx) abort();
    }
    puts("seed\tid\tbits\tn_hex\tk\tmethod\tsteps\tP\tQ\tsumQ\tfallback\tchosen_k\twall_ns\tcpu_ns");
    char line[200],hex[28];
    if (!fgets(line,sizeof(line),stdin)) return 2;
    mpz_t n;
    mpz_init(n);
    unsigned count=0;
    while (fgets(line,sizeof(line),stdin)) {
        unsigned seed,id,bits,k,kclass;
        unsigned long p,q;
        if (sscanf(line,"%u %u %u %27s %lx %lx %u %u",&seed,&id,&bits,hex,&p,&q,&k,&kclass)!=8 ||
            mpz_set_str(n,hex,16) || p>=q || !n_is_prime(p) || !n_is_prime(q) ||
            bits!=mpz_sizeinbase(n,2) || bits>104 || bits<72 || !k || k>1023) abort();
        Wide input=(Wide)p*q;
        if ((input>>64)!=mpz_getlimbn(n,1) || (uint64_t)input!=mpz_getlimbn(n,0)) abort();
        Wide d=input*k;
        if ((d&7)!=1) abort();
        uint64_t wall[METHODS][REPS], cpu[METHODS][REPS];
        unsigned fallback[METHODS]={0};
        State result[METHODS]={0};
        for (int rep=-1;rep<REPS;++rep) {
            for (unsigned slot=0;slot<METHODS;++slot) {
                unsigned m=(count+2*(unsigned)(rep+1)+(id%2 ? METHODS-slot : slot))%METHODS;
                unsigned predecessor=stock_only ? 0 : (id+m+(unsigned)(rep+1))%2;
                Answer condition=complete(n,bits,predecessor);
                if (condition.p!=p || condition.q!=q) abort();
                Answer a={0};
                State end={0};
                uint64_t c=nanos(CLOCK_THREAD_CPUTIME_ID),w=nanos(CLOCK_MONOTONIC);
                if (m<2) a=complete(n,bits,m);
                else end=prefix(d,m>=7,budgets[(m-2)%5]);
                w=nanos(CLOCK_MONOTONIC)-w;
                c=nanos(CLOCK_THREAD_CPUTIME_ID)-c;
                if (m<2 && (a.p!=p || a.q!=q || (m==1 && lp_observed!=kclass))) abort();
                if (rep<0) { result[m]=end; fallback[m]=a.fallback; }
                else {
                    if (!same(end,result[m]) || a.fallback!=fallback[m]) abort();
                    wall[m][rep]=w;
                    cpu[m][rep]=c;
                }
            }
        }
        for (unsigned m=0;m<METHODS;++m) {
            printf("%u\t%u\t%u\t%s\t%u\t%u\t%u\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%u\t%u",
                   seed,id,bits,hex,k,m,m<2 ? 0 : budgets[(m-2)%5],result[m].p,result[m].q,result[m].sum,
                   fallback[m],m==1 ? kclass : k);
            for (unsigned clock=0;clock<2;++clock) {
                putchar('\t');
                for (unsigned r=0;r<REPS;++r) printf("%s%" PRIu64,r ? "," : "",clock ? cpu[m][r] : wall[m][r]);
            }
            putchar('\n');
        }
        ++count;
    }
    for (unsigned a=0;a<2;++a) for (unsigned v=0;v<2;++v) kernels[a][v].destroy(kernels[a][v].ctx);
    mpz_clear(n);
    return !count || ferror(stdin) || fflush(stdout) || ferror(stdout);
}
