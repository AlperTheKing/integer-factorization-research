/* Fresh-process Darwin RSS and exact native allocation-capacity measurements. */
#define main unused_multiplier_main
#include "../lp104/multiplier.c"
#undef main
#include "service.h"
#include <sys/resource.h>
/* Include the existing collector so the memory build can identify its slot
   capacities and resize accounting. Production code compiles it separately. */
#define MAX_BASE FUSED_MAX_BASE
#define LP_LIMIT FUSED_LP_LIMIT
#include "../cfrac104/fused.c"
#undef MAX_BASE
#undef LP_LIMIT

static struct {
    size_t bytes, fixed, current;
    unsigned cols, words, ranks, distinct, slots, keys;
} observed;

static void observe(void)
{
    size_t bytes=fused_workspace_bytes();
    if (bytes<=observed.bytes) return;
    observed.bytes=bytes;
    observed.fixed=fixed_bytes();
    observed.current=observed.fixed+state.key_cap*sizeof(Key)
        +(size_t)state.anchor_cap*(sizeof(Pair)+state.words*sizeof(uint64_t));
    observed.cols=state.count+1;
    observed.words=state.words;
    observed.ranks=state.rank;
    observed.distinct=state.anchors;
    observed.slots=state.anchor_cap;
    observed.keys=state.key_cap;
}

static Wide measure_begin(Wide n,unsigned k,const unsigned *primes,unsigned count,
                          unsigned cap,unsigned half)
{
    observe();
    return fused_begin(n,k,primes,count,cap,half);
}

static void measure_end(void)
{
    observe();
    fused_end();
}

#define fused_begin measure_begin
#define fused_end measure_end
#include "service.c"
#undef fused_begin
#undef fused_end

DECLARE_KERNEL(sr_kmpqs1);
DECLARE_KERNEL(sr_kmpqs3);
size_t service_struct1(void),service_struct3(void),service_owned1(void *),service_owned3(void *);
static uint64_t rss_peak(void)
{
    struct rusage u;
    if (getrusage(RUSAGE_SELF,&u)) abort();
    return (uint64_t)u.ru_maxrss;
}

int main(int argc,char **argv)
{
    const char *labels[]={"stock","classic","disabled","online","single4","double4","single16","double16"};
    if (argc!=2) return 2;
    if (!strcmp(argv[1],"--header")) {
        puts("method\tn\tfallback\tboot_rss_B\tready_rss_B\tpeak_rss_B\tnative_small_struct_B"
             "\tnative_large_struct_B\tnative_small_cold_owned_B\tnative_large_cold_owned_B"
             "\tnative_pair_peak_owned_B\tplan_static_B\tfused_peak_B\tfused_fixed_B"
             "\tfused_post_resize_B\tcolumns\twords\trank_at_end_of_peak_attempt"
             "\tdistinct_at_end_of_peak_attempt\trow_slots\tkey_slots");
        return 0;
    }
    unsigned m=strtoul(argv[1],NULL,10);
    if (m>=8) return 2;
    unsigned cls=m?1:0;
    if (m>=2) { kernels[cls][0]=(Kernel)INSTANCE(sr_kmpqs1); kernels[cls][1]=(Kernel)INSTANCE(sr_kmpqs3); }
    flint_set_num_threads(1);
    uint64_t boot=rss_peak();
    for(unsigned v=0;v<2;++v) {
        kernels[cls][v].ctx=kernels[cls][v].create();
        if(!kernels[cls][v].ctx) abort();
    }
    uint64_t ready=rss_peak();
    void *small=kernels[cls][0].ctx, *large=kernels[cls][1].ctx;
    size_t cold_small=service_owned1(small),cold_large=service_owned3(large);
    size_t peak_owned=cold_small+cold_large;
    fb_enabled=m>=3; service_cap=m>=6 ? 16 : m>=4 ? 4 : 0; service_degree=(m==5 || m==7) ? 2 : 1;
    mpz_t n;
    mpz_init(n);
    char line[192],hex[28];
    unsigned num=0,fallback=0;
    if (!fgets(line,sizeof(line),stdin)) return 2;
    while(fgets(line,sizeof(line),stdin)) {
        unsigned seed,id,bits;
        unsigned long p,q;
        if(sscanf(line,"%u %u %u %27s %lx %lx",&seed,&id,&bits,hex,&p,&q)!=6
           || mpz_set_str(n,hex,16) || bits!=mpz_sizeinbase(n,2) || bits<72 || bits>104) abort();
        fb_divisor=0;
        Answer result=complete(n,bits,cls);
        if (result.p!=p || result.q!=q) abort();
        fallback+=result.fallback;
        if (fb_enabled) service_end();
        size_t owned=service_owned1(small)+service_owned3(large);
        if(owned>peak_owned) peak_owned=owned;
        ++num;
    }
    uint64_t end=rss_peak();
    printf("%s\t%u\t%u\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64
           "\t%zu\t%zu\t%zu\t%zu\t%zu\t%zu\t%zu\t%zu\t%zu\t%u\t%u\t%u\t%u\t%u\t%u\n",
           labels[m],num,fallback,boot,ready,end,service_struct1(),service_struct3(),
           cold_small,cold_large,peak_owned,sizeof(plan),observed.bytes,observed.fixed,
           observed.current,observed.cols,observed.words,observed.ranks,observed.distinct,
           observed.slots,observed.keys);
    for(unsigned v=0;v<2;++v) kernels[cls][v].destroy(kernels[cls][v].ctx);
    mpz_clear(n);
    return num!=132 || ferror(stdin) || fflush(stdout);
}
