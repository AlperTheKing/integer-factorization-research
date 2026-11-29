#include "../batch104/experiment.h"
#include "stage.h"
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

#ifdef HYPER_CRT_BENCH
#include "crt.h"
#ifdef HYPER_EXT_BENCH
#ifdef HYPER_BSGS_BENCH
#include "bsgs.h"
enum { CLASSICAL, STOCK, FLINT, PARI, YAFU_FERMAT, METHODS=12, REPS=4 };
#else
enum { CLASSICAL, STOCK, FLINT, PARI, YAFU_FERMAT, METHODS=13, REPS=4 };
#endif
#else
#ifdef HYPER_BSGS_BENCH
#include "bsgs.h"
enum { FAMILIES=5 };
#else
enum { FAMILIES=7 };
#endif
enum { CLASSICAL, STOCK, FLINT, PARI, YAFU_FERMAT, METHODS=4+3*FAMILIES, REPS=4 };
#endif
#else
enum { CLASSICAL, STOCK, FLINT, PARI, YAFU_FERMAT, HART, SHORT, LONG,
       PORTFOLIO=LONG+4, METHODS=PORTFOLIO+4, REPS=6 };
static const unsigned multipliers[]={1,2,3,5,6,7,10,12,14,15,20,21,24,28,30,35};
#endif
static unsigned policy,calls;
static Word split;
extern unsigned lp_policy;
void service_init(void);
void service_clear(void);
void moment_service(Word,Factors *,unsigned);
Word bench_yafu(Word,uint64_t,unsigned);

static uint64_t nanos(clockid_t clk)
{
#ifdef __APPLE__
    if (clk==CLOCK_MONOTONIC)
        return (uint64_t)((Word)mach_absolute_time()*timebase.numer/timebase.denom);
#endif
    struct timespec t;
    if (clock_gettime(clk,&t)) abort();
    return UINT64_C(1000000000)*(uint64_t)t.tv_sec+(uint64_t)t.tv_nsec;
}

/* One integer Newton correction above the binary64 exact-integer range.
   Benchmark radicands are less than 2^125, so t+1 fits a single word. */
#ifndef HYPER_CRT_BENCH
static uint64_t ceil_root(Word n)
{
    uint64_t t=(uint64_t)sqrt((double)n);
    if (t>UINT64_C(1)<<53) t=(uint64_t)(((Word)t+n/t)/2);
    while ((Word)t*t<n) ++t;
    while (t && (Word)(t-1)*(t-1)>=n) --t;
    return t;
}

static Word gcd_word(Word a,Word b)
{
    while (b) { Word r=a%b; a=b; b=r; }
    return a;
}
#endif

typedef struct {
    unsigned hit_k,offset;
    uint64_t span,survivors,roots,blocks;
#ifdef HYPER_CRT_BENCH
    uint64_t left,right;
#endif
#ifdef HYPER_EXT_BENCH
    unsigned second;
#endif
} Counts;

#if defined(HYPER_EXT_BENCH) && defined(HYPER_BSGS_BENCH)
#include "bsgs_ext.inc"
#elif defined(HYPER_EXT_BENCH)
#include "ext_bench.inc"
#elif defined(HYPER_CRT_BENCH)
static Word search(Word n,unsigned m,Counts *s)
{
    if (m<4 || m>=METHODS) abort();
    unsigned i=m-4, family=i%FAMILIES, limit=1u<<(16+4*(i/FAMILIES));
    Word d;
    if (s) *s=(Counts){.offset=UINT32_MAX};
    if (family<2) {
        HyperStats h={0};
        d=hyper_split(n,1,limit,family==0 ? HYPER_WHEEL : HYPER_STRIDE_MASK,s?&h:NULL);
        if (s) {s->span=h.span;s->survivors=h.survivors;s->roots=h.roots;s->blocks=h.blocks;s->offset=h.split_offset;}
#ifdef HYPER_BSGS_BENCH
    } else if (family>=3) {
        BsgsStats b={0};
        d=bsgs_split(n,limit,family==4,s?&b:NULL);
        if (s) {s->left=b.babies;s->right=b.giants;s->blocks=b.stride;s->survivors=b.collisions;s->roots=b.square_tests;s->offset=b.offset;}
#endif
    } else {
        CrtStats c={0};
#ifdef HYPER_BSGS_BENCH
        d=crt_split(n,limit,4,s?&c:NULL);
#else
        d=crt_split(n,limit,family-2,s?&c:NULL);
#endif
        if (s) {s->survivors=c.candidates;s->roots=c.roots;s->blocks=c.intervals;s->offset=c.offset;s->left=c.left;s->right=c.right;}
    }
    if (d && s) s->hit_k=1;
    return d;
}
#else
#ifdef HYPER_MATCH
static int skip_search;
#endif
/* Hart's multiplier 480, one ceiling-square attempt per i. The difference
   x^2-480iN lies below N throughout this fixed panel and equals x^2 mod N. */
static Word hart(Word n,Counts *s)
{
    static const uint64_t squares64=UINT64_C(0x0202021202030213);
    for (unsigned i=1;i<=4096;++i) {
        Word d=n*(480*i);
        uint64_t x=ceil_root(d);
        Word rest=(Word)x*x-d;
        if (s) ++s->span;
        if (rest>=n || rest>UINT64_MAX) abort();
        if (!((squares64>>(rest&63))&1)) continue;
        if (s) { ++s->survivors; ++s->roots; }
        uint64_t y=(uint64_t)sqrt((double)(uint64_t)rest);
        if ((Word)y*y!=rest) continue;
        Word g=gcd_word(x-y,n);
        if (g>1 && g<n) {
            if (s) { s->hit_k=480*i; s->offset=i-1; }
            return g;
        }
    }
    return 0;
}

static Word search(Word n,unsigned m,Counts *s)
{
#ifdef HYPER_MATCH
    if (skip_search) return 0;
#endif
    if (s) *s=(Counts){.offset=UINT32_MAX};
    if (m==YAFU_FERMAT) {
        Word d=bench_yafu(n,ceil_root(4*n),65536);
        if (d && s) { s->hit_k=1; s->offset=(unsigned)(d+n/d-ceil_root(4*n)); }
        return d;
    }
    if (m==HART) return hart(n,s);
    if (m<SHORT || m>=METHODS) abort();
    unsigned sz=m>=PORTFOLIO ? sizeof(multipliers)/sizeof(*multipliers) : 1;
    unsigned terms=m==SHORT ? 256 : m<PORTFOLIO ? 65536 : 4096;
    unsigned mode=m==SHORT ? 0 : m<PORTFOLIO ? m-LONG : m-PORTFOLIO;
    for (unsigned j=0;j<sz;++j) {
        HyperStats q={0};
        Word d=hyper_split(n,multipliers[j],terms,mode,s ? &q : NULL);
        if (s) {
            s->span+=q.span; s->survivors+=q.survivors; s->roots+=q.roots; s->blocks+=q.blocks;
            if (d) {s->hit_k=multipliers[j];s->offset=q.split_offset;}
        }
        if (d) return d;
    }
    return 0;
}
#endif

void portfolio_rough(Word n,Factors *out,unsigned submethod)
{
    if (submethod || ++calls!=1) abort();
    if (n<=UINT64_MAX) { ecm_rough(n,out,1); return; }
    if (ecm_rough_prime(n)) { factor_add(out,n,1); return; }
    split=policy>=YAFU_FERMAT ? search(n,policy,NULL) : 0;
    if (!split) { qs_policy_composite(n,out,1); return; }
    if (split<2 || split>=n || n%split) abort();
    qs_policy_rough(split,out,1); qs_policy_rough(n/split,out,1);
}

typedef struct { uint64_t wall,cpu; } Time;
static Time complete(Word n,uint64_t p,uint64_t q,unsigned m)
{
    policy=m; calls=0; split=0;
    Factors out={0};
    uint64_t c=nanos(CLOCK_THREAD_CPUTIME_ID),w=nanos(CLOCK_MONOTONIC);
    if (m>=STOCK && m<=PARI) {
        const unsigned ids[]={0,2,0,1};
        moment_service(n,&out,ids[m]);
    } else {
        lp_policy=1;
        batch_factor(&n,&out,1,0,20);
    }
    Time t;
    t.wall=nanos(CLOCK_MONOTONIC)-w; t.cpu=nanos(CLOCK_THREAD_CPUTIME_ID)-c;
    if ((m==CLASSICAL || m>=YAFU_FERMAT) && calls!=1) abort();
    if (out.count!=2 || out.exp[0]!=1 || out.exp[1]!=1 ||
        !((out.prime[0]==p && out.prime[1]==q)||(out.prime[0]==q && out.prime[1]==p)) ||
        (split && split!=p && split!=q)) abort();
    return t;
}

#ifdef HYPER_MATCH
#include "bench_match.inc"
#else
static void benchmark(Word n,uint64_t p,uint64_t q,unsigned seed,unsigned id,unsigned bits,
                      const char *hex,const char *panel)
{
    Time times[METHODS][REPS];
    Word hits[METHODS];
    for (int rep=-1;rep<REPS;++rep) {
        for (unsigned slot=0;slot<METHODS;++slot) {
            unsigned m=(id+2*(unsigned)(rep+1)+(id%2 ? METHODS-slot : slot))%METHODS;
            (void)complete(n,p,q,CLASSICAL);
            Time t=complete(n,p,q,m);
            if (rep<0) hits[m]=split;
            else {
                if (hits[m]!=split) abort();
                times[m][rep]=t;
            }
        }
    }
    for (unsigned m=0;m<METHODS;++m) {
        Counts s={.offset=UINT32_MAX};
        if (m>=YAFU_FERMAT && search(n,m,&s)!=hits[m]) abort();
        printf("%u\t%u\t%u\t%s\t%s\t%u\t%" PRIx64 "\t%u\t%u\t%" PRIu64 "\t%" PRIu64
               "\t%" PRIu64 "\t%" PRIu64,seed,id,bits,hex,panel,m,(uint64_t)hits[m],s.hit_k,
               s.offset,s.span,s.survivors,s.roots,s.blocks);
#ifdef HYPER_CRT_BENCH
        printf("\t%" PRIu64 "\t%" PRIu64,s.left,s.right);
#endif
#ifdef HYPER_EXT_BENCH
        printf("\t%u",s.second);
#endif
        for (unsigned cpu=0;cpu<2;++cpu) {
            putchar('\t');
            for (unsigned j=0;j<REPS;++j) printf("%s%" PRIu64,j?",":"",cpu?times[m][j].cpu:times[m][j].wall);
        }
        putchar('\n');
    }
}
#endif

int main(void)
{
#ifdef __APPLE__
    if (mach_timebase_info(&timebase)!=KERN_SUCCESS || !timebase.denom) abort();
#endif
    service_init();
    uint64_t start=nanos(CLOCK_MONOTONIC);
    size_t bytes=hyper_init();
    printf("# hyper_shared_bytes=%zu hyper_warm_init_ns=%" PRIu64 "\n",bytes,nanos(CLOCK_MONOTONIC)-start);
#ifdef HYPER_CRT_BENCH
    start=nanos(CLOCK_MONOTONIC);
    bytes=crt_init();
    printf("# crt_shared_bytes=%zu crt_init_ns=%" PRIu64 "\n",bytes,nanos(CLOCK_MONOTONIC)-start);
#endif
#ifdef HYPER_BSGS_BENCH
    start=nanos(CLOCK_MONOTONIC);
    bytes=bsgs_init();
    printf("# bsgs_shared_bytes=%zu bsgs_init_ns=%" PRIu64 "\n",bytes,nanos(CLOCK_MONOTONIC)-start);
#endif
#ifdef HYPER_EXT_BENCH
    start=nanos(CLOCK_MONOTONIC);
    bytes=crt_extended_init();
    printf("# crt_extra_bytes=%zu crt_extra_init_ns=%" PRIu64 "\n",bytes,nanos(CLOCK_MONOTONIC)-start);
#endif
    char line[320],hex[28],panel[20];
    if (!fgets(line,sizeof(line),stdin)) return 2;
#ifdef HYPER_MATCH
    puts("seed\tid\tbits\tn_hex\tprior\tmethod\tk\twall_ns\tcpu_ns");
#else
    puts("seed\tid\tbits\tn_hex\tpanel\tmethod\tdivisor_hex\thit_k\toffset\tspan\tsurvivors\troots\tblocks"
#ifdef HYPER_CRT_BENCH
         "\tleft\tright"
#endif
#ifdef HYPER_EXT_BENCH
         "\tsecond"
#endif
         "\twall_ns\tcpu_ns");
#endif
    mpz_t value;
    mpz_init(value);
    unsigned count=0;
    while (fgets(line,sizeof(line),stdin)) {
        unsigned seed,id,bits;
        uint64_t p,q;
        if (sscanf(line,"%u %u %u %27s %" SCNx64 " %" SCNx64 " %19s",&seed,&id,&bits,hex,&p,&q,panel)!=7 ||
            mpz_set_str(value,hex,16) || bits<72 || bits>104 || mpz_sizeinbase(value,2)!=bits ||
            p>=q || !n_is_prime(p) || !n_is_prime(q)) abort();
        Word n=word_from_mpz(value);
        if ((Word)p*q!=n) abort();
        benchmark(n,p,q,seed,id,bits,hex,panel); ++count;
    }
    mpz_clear(value); service_clear();
#ifdef HYPER_CRT_BENCH
    crt_clear();
#endif
    return !count || ferror(stdin) || fflush(stdout) || ferror(stdout);
}
