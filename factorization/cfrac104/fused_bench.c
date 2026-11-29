#define main original_multiplier_driver
#include "../lp104/multiplier.c"
#undef main
#include "fused_bench_hook.h"
#include <string.h>

DECLARE_KERNEL(fb_kmpqs1);
DECLARE_KERNEL(fb_kmpqs3);
enum { FUSED_METHODS=8 };
static const unsigned caps[]={0,0,0,0,256,1024,4096,16384};
static Kernel fused_kernels[]={INSTANCE(fb_kmpqs1),INSTANCE(fb_kmpqs3)}, stock[2];
unsigned fb_enabled, fb_attempts, fb_polys, fb_k;
FusedWord fb_divisor;
static unsigned cap, active, cf_steps, cf_rows, sieve_rows, origin;
static size_t peak_bytes;

static void close_rows(void)
{
    if (active) {
        cf_steps+=fused_seed_steps();
        cf_rows+=fused_seed_rows();
        sieve_rows+=fused_sieve_rows();
        size_t bytes=fused_workspace_bytes();
        if (bytes>peak_bytes) peak_bytes=bytes;
        fused_end();
        active=0;
    }
}

int fb_start(const mpz_t n,unsigned k,const unsigned *primes,unsigned count)
{
    close_rows();
    FusedWord input=(FusedWord)mpz_getlimbn(n,0) | (FusedWord)mpz_getlimbn(n,1)<<64;
    active=1;
    fb_divisor=fused_begin(input,k,primes,count,cap,1);
    if (fb_divisor) origin=1;
    return fb_divisor!=0;
}

int fb_accept(FusedWord x,const uint16_t *exps,unsigned residual)
{
    unsigned indices[256],count=0,negative=0;
    if (*exps>256) abort();
    for (unsigned j=1;j<=*exps;++j) {
        if (exps[j]) indices[count++]=exps[j]-1;
        else negative^=1;
    }
    fb_divisor=fused_row(x,negative,indices,count,residual);
    if (fb_divisor) origin=2;
    return fb_divisor!=0;
}

typedef struct {
    unsigned attempts,polys,steps,rows,sieve_rows,source,k,fallback;
    uint64_t divisor;
    size_t workspace;
} Info;
typedef struct {uint64_t wall,cpu;} Time;

static Time trial(mpz_t n,unsigned bits,uint64_t p,uint64_t q,unsigned m,Info *info)
{
    unsigned v=bits>KMPQS1_MAX_BITS;
    kernels[0][v]=m<2 ? stock[v] : fused_kernels[v];
    fb_enabled=m>=3;
    cap=caps[m];
    fb_divisor=0;
    peak_bytes=0;
    fb_attempts=fb_polys=fb_k=cf_steps=cf_rows=sieve_rows=origin=0;
    if (active) abort();
    uint64_t c=nanos(CLOCK_THREAD_CPUTIME_ID),w=nanos(CLOCK_MONOTONIC);
    Answer a=complete(n,bits,m==1);
    close_rows();
    Time t;
    t.wall=nanos(CLOCK_MONOTONIC)-w;
    t.cpu=nanos(CLOCK_THREAD_CPUTIME_ID)-c;
    if (a.p!=p || a.q!=q || (fb_divisor && fb_divisor!=p && fb_divisor!=q) ||
        (m>=2 && !a.fallback && !fb_attempts)) abort();
    *info=(Info){fb_attempts,fb_polys,cf_steps,cf_rows,sieve_rows,origin,m==1 ? lp_observed : fb_k,a.fallback,
                 (uint64_t)fb_divisor,peak_bytes};
    return t;
}

int main(void)
{
#ifdef __APPLE__
    if (mach_timebase_info(&tb)!=KERN_SUCCESS || !tb.denom) abort();
#endif
    flint_set_num_threads(1);
    for (unsigned v=0;v<2;++v) {
        fused_kernels[v].ctx=fused_kernels[v].create();
        for (unsigned a=0;a<2;++a) kernels[a][v].ctx=kernels[a][v].create();
        stock[v]=kernels[0][v];
        if (!fused_kernels[v].ctx || !stock[v].ctx || !kernels[1][v].ctx) abort();
    }
    puts("seed\tid\tbits\tn_hex\tmethod\tcap\tk\tattempts\tstop_poly\tcf_steps\tcf_rows\tsieve_rows\tsource\tdivisor_hex\tfallback\tworkspace_bytes\twall_ns\tcpu_ns");
    char line[192],hex[28];
    if (!fgets(line,sizeof(line),stdin)) return 2;
    mpz_t n;
    mpz_init(n);
    unsigned row=0;
    while (fgets(line,sizeof(line),stdin)) {
        unsigned seed,id,bits;
        uint64_t p,q;
        if (sscanf(line,"%u %u %u %27s %" SCNx64 " %" SCNx64,&seed,&id,&bits,hex,&p,&q)!=6 ||
            mpz_set_str(n,hex,16) || p>=q || !n_is_prime(p) || !n_is_prime(q) ||
            bits!=mpz_sizeinbase(n,2) || bits>104 || bits<72) abort();
        FusedWord product=(FusedWord)p*q;
        if ((uint64_t)product!=mpz_getlimbn(n,0) || (uint64_t)(product>>64)!=mpz_getlimbn(n,1)) abort();
        Info info[FUSED_METHODS];
        Time times[FUSED_METHODS][REPS];
        for (int rep=-1;rep<REPS;++rep) for (unsigned slot=0;slot<FUSED_METHODS;++slot) {
            unsigned m=(row+2*(unsigned)(rep+1)+(id%2 ? FUSED_METHODS-slot : slot))%FUSED_METHODS;
            Info ignored,s;
            (void)trial(n,bits,p,q,(id+m+(unsigned)(rep+1))%2,&ignored);
            Time t=trial(n,bits,p,q,m,&s);
            if (rep<0) info[m]=s;
            else {
                if (memcmp(&info[m],&s,sizeof(s))) abort();
                times[m][rep]=t;
            }
        }
        for (unsigned m=0;m<FUSED_METHODS;++m) {
            Info s=info[m];
            if (m>=3 && s.attempts==1 && (s.k!=info[2].k || s.polys>info[2].polys)) abort();
            const char *source=s.source==1 ? "cf" : s.source==2 ? "sieve" : "native";
            printf("%u\t%u\t%u\t%s\t%u\t%u\t%u\t%u\t%u\t%u\t%u\t%u\t%s\t%" PRIx64 "\t%u\t%zu",
                   seed,id,bits,hex,m,caps[m],m ? s.k : info[2].k,s.attempts,s.polys,s.steps,s.rows,s.sieve_rows,
                   source,s.divisor,s.fallback,s.workspace);
            for (unsigned clock=0;clock<2;++clock) {
                putchar('\t');
                for (unsigned r=0;r<REPS;++r)
                    printf("%s%" PRIu64,r ? "," : "",clock ? times[m][r].cpu : times[m][r].wall);
            }
            putchar('\n');
        }
        ++row;
    }
    mpz_clear(n);
    for (unsigned v=0;v<2;++v) {
        stock[v].destroy(stock[v].ctx);
        kernels[1][v].destroy(kernels[1][v].ctx);
        fused_kernels[v].destroy(fused_kernels[v].ctx);
    }
    return !row || ferror(stdin) || fflush(stdout) || ferror(stdout);
}
