#define main upstream_multiplier_driver
#include "../lp104/multiplier.c"
#undef main
#include "service.h"
#include <string.h>
#include <sys/resource.h>

DECLARE_KERNEL(sr_kmpqs1); DECLARE_KERNEL(sr_kmpqs3);
enum { NM=12 };
typedef struct {const char *name;unsigned top,limit,shared;} Policy;
static const Policy methods[NM]={
    {"stock",1,0,0},{"classic",1,0,0},{"disabled",1,0,0},{"online",1,0,1},
    {"solo2x4",2,4,0},{"union2x4",2,4,1},{"solo2x16",2,16,0},{"union2x16",2,16,1},
    {"solo4x4",4,4,0},{"union4x4",4,4,1},{"solo4x16",4,16,0},{"union4x16",4,16,1}
};
static Kernel priv[NM][2];
static const Kernel altered[]={{sr_kmpqs1_ctx_new,sr_kmpqs1_ctx_free,mm_run1,NULL},
                               {sr_kmpqs3_ctx_new,sr_kmpqs3_ctx_free,mm_run3,NULL}};

typedef struct {uint64_t wall,cpu; Answer answer; unsigned k;} Result;
static Result invoke(unsigned m,mpz_t n,unsigned bits) {
    unsigned c=m?1:0,w=bits>KMPQS1_MAX_BITS;
    const Policy *p=methods+m;
    kernels[c][w]=priv[m][w];
    mm_stats=(MMStats){0};
    mm_select(p->top,p->limit,p->shared,m>=3);
    uint64_t cpu=nanos(CLOCK_THREAD_CPUTIME_ID),wall=nanos(CLOCK_MONOTONIC);
    Answer answer=complete(n,bits,c);
    return (Result){nanos(CLOCK_MONOTONIC)-wall,nanos(CLOCK_THREAD_CPUTIME_ID)-cpu,answer,lp_observed};
}

static uint64_t rss(void) {
    struct rusage u;
    if(getrusage(RUSAGE_SELF,&u)) abort();
#ifdef __APPLE__
    return (uint64_t)u.ru_maxrss;
#else
    return 1024*(uint64_t)u.ru_maxrss;
#endif
}

int main(int argc,char **argv) {
    int memory=argc==3 && !strcmp(argv[1],"--memory");
    int audit=argc==2 && !strcmp(argv[1],"--audit");
    unsigned selected=memory ? strtoul(argv[2],NULL,10):0;
    if(selected>=NM || (argc!=1 && !memory && !audit))return 2;
#ifdef __APPLE__
    if(mach_timebase_info(&tb)!=KERN_SUCCESS || !tb.denom)abort();
#endif
    flint_set_num_threads(1);
    uint64_t boot=rss();
    for(unsigned m=0;m<NM;++m) if(!memory || m==selected) for(unsigned v=0;v<2;++v){
        priv[m][v]=m<2 ? kernels[m][v] : altered[v];
        priv[m][v].ctx=priv[m][v].create();
        if(!priv[m][v].ctx)abort();
    }
    uint64_t ready=rss();
    if(!memory)puts("seed\tid\tbits\tn_hex\tmethod\trep\torder\tp_hex\tq_hex\tfallback\tk\tattempts\tmissing\tr1\tr2\tr3\tr4\tk1\tk2\tk3\tk4\trows\tprefix_rows\tpromoted\tsource\tsource_rank\tworkspace_B\twall_ns\tcpu_ns");
    mpz_t n;mpz_init(n);
    if(!audit && !memory) {
        const char *warm[]={"a7141673992067ce071d","b3237d9c216fea97f37a948025"};
        for(unsigned m=0;m<NM;++m)for(unsigned w=0;w<2;++w) {
            mpz_set_str(n,warm[w],16);(void)invoke(m,n,mpz_sizeinbase(n,2));
        }
    }
    char line[192],hex[28];if(!fgets(line,sizeof(line),stdin))return 2;
    unsigned row=0,fallback=0;
    /* A Williams order balances both first-order predecessor and time-slot. */
    static const unsigned schedule[NM]={0,1,11,2,10,3,9,4,8,5,7,6};
    while(fgets(line,sizeof(line),stdin)) {
        unsigned seed,id,bits;unsigned long p,q;
        if(sscanf(line,"%u %u %u %27s %lx %lx",&seed,&id,&bits,hex,&p,&q)!=6 ||
            mpz_set_str(n,hex,16) || mpz_sizeinbase(n,2)!=bits || bits<72 || bits>104 ||
            p>=q || !n_is_prime(p) || !n_is_prime(q) || (FusedWord)p*q!=((FusedWord)mpz_getlimbn(n,1)<<64|mpz_getlimbn(n,0)))abort();
        for(unsigned rep=0;rep<(!memory && !audit ? NM:1);++rep)for(unsigned pos=0;pos<(memory?1:NM);++pos) {
            unsigned m=memory ? selected : (schedule[pos]+row+rep)%NM;
            Result r=invoke(m,n,bits);
            if(r.answer.p!=p || r.answer.q!=q)abort();
            fallback+=r.answer.fallback;
            if(memory)continue;
            printf("%u\t%u\t%u\t%s\t%s\t%u\t%u\t%lx\t%lx\t%u\t%u\t%u\t%u",seed,id,bits,hex,methods[m].name,rep,pos,p,q,r.answer.fallback,r.k,mm_stats.attempts,mm_stats.missing);
            for(unsigned j=0;j<4;++j)printf("\t%u",mm_stats.polys[j]);
            for(unsigned j=0;j<4;++j)printf("\t%u",mm_stats.choices[j]);
            printf("\t%u\t%u\t%u\t%u\t%u\t%zu\t%" PRIu64 "\t%" PRIu64 "\n",mm_stats.native_rows,mm_stats.prefix_rows,mm_stats.promoted,mm_stats.source,mm_stats.source_rank,mm_stats.workspace,r.wall,r.cpu);
        }
        ++row;
    }
    if(memory)printf("%s\t%u\t%u\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%zu\n",methods[selected].name,row,fallback,boot,ready,rss(),mm_plan_bytes());
    for(unsigned m=0;m<NM;++m) if(!memory||m==selected)for(unsigned v=0;v<2;++v)priv[m][v].destroy(priv[m][v].ctx);
    mpz_clear(n);return !row || ferror(stdin) || fflush(stdout);
}
