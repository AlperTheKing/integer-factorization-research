/* Complete and verify native full factorizations without giving solvers the labels. */
#define main multiplier_driver
#include "../lp104/multiplier.c"
#undef main
#include "../batch104/experiment.h"
#ifndef BENCH_MODES_HEADER
#define BENCH_MODES_HEADER "bench_modes.h"
#endif
#include BENCH_MODES_HEADER

DECLARE_KERNEL(ad_kmpqs1);
DECLARE_KERNEL(ad_kmpqs3);
static Kernel reference[2], patched[]={INSTANCE(ad_kmpqs1),INSTANCE(ad_kmpqs3)};
#ifdef ADIC_SENSITIVITY
DECLARE_KERNEL(silent_kmpqs1);
DECLARE_KERNEL(silent_kmpqs3);
static Kernel silent[]={INSTANCE(silent_kmpqs1),INSTANCE(silent_kmpqs3)};
static Kernel conditioning[2][2];
static int conditioning_call;
#endif

typedef struct { uint64_t wall,cpu; } Sample;

static Answer library_result(mpz_t n, int pari)
{
    Word input=word_from_mpz(n);
    Factors f={0};
    back_factor(input,&f,pari);
    if (f.count!=2 || f.exp[0]!=1 || f.exp[1]!=1 || f.prime[0]>ULONG_MAX || f.prime[1]>ULONG_MAX ||
        f.prime[0]*f.prime[1]!=input || !n_is_prime((ulong)f.prime[0]) || !n_is_prime((ulong)f.prime[1])) abort();
    ulong a=(ulong)f.prime[0], b=(ulong)f.prime[1];
    return (Answer){a<b?a:b,a<b?b:a,0};
}

static Sample trial(mpz_t n,unsigned bits,unsigned method,Answer *a,int counted,Audit *stats)
{
    const Spec spec=specs[method];
    unsigned v=bits>KMPQS1_MAX_BITS;
    kernels[1][v]=spec.service==ADIC ? patched[v] : reference[v];
#ifdef ADIC_SENSITIVITY
    if (conditioning_call) kernels[1][v]=conditioning[spec.service==ADIC][v];
    else if (spec.service==ADIC && !counted) kernels[1][v]=silent[v];
#endif
    configure(spec,counted);
    uint64_t c=nanos(CLOCK_THREAD_CPUTIME_ID),w=nanos(CLOCK_MONOTONIC);
    if (spec.service==FLINT || spec.service==PARI) *a=library_result(n,spec.service==PARI);
    else *a=complete(n,bits,spec.service!=STOCK);
    Sample s;
    s.wall=nanos(CLOCK_MONOTONIC)-w;
    s.cpu=nanos(CLOCK_THREAD_CPUTIME_ID)-c;
    if (counted) *stats=audit_result(spec);
    return s;
}

static void init_group(const char *name, Kernel group[2])
{
    uint64_t start=nanos(CLOCK_MONOTONIC);
    for (unsigned v=0;v<2;++v) if (!(group[v].ctx=group[v].create())) abort();
    printf("# context_%s_ns=%" PRIu64 "\n",name,nanos(CLOCK_MONOTONIC)-start);
}

int main(void)
{
#ifdef __APPLE__
    if (mach_timebase_info(&tb)!=KERN_SUCCESS || !tb.denom) abort();
#endif
    uint64_t start=nanos(CLOCK_MONOTONIC);
    back_init();
    printf("# context_libraries_ns=%" PRIu64 "\n",nanos(CLOCK_MONOTONIC)-start);
    init_group("stock",kernels[0]);
    init_group("classical",kernels[1]);
    init_group("patched",patched);
    for (unsigned v=0;v<2;++v) reference[v]=kernels[1][v];
#ifdef ADIC_SENSITIVITY
    init_group("counterfree",silent);
    for (unsigned v=0;v<2;++v) {
        conditioning[0][v]=reference[v];
        conditioning[1][v]=silent[v];
    }
    init_group("conditioning_classical",conditioning[0]);
    init_group("conditioning_patched",conditioning[1]);
#endif
    puts("seed\tid\tbits\tn_hex\tmethod\tprime1_hex\tprime2_hex\tfallback\tk\t" AUDIT_COLUMNS "\twall_ns\tcpu_ns");
    char line[256],hex[28];
    if (!fgets(line,sizeof(line),stdin)) return 2;
    mpz_t n;
    mpz_init(n);
    unsigned row=0;
    while (fgets(line,sizeof(line),stdin)) {
        unsigned seed,id,bits;
        ulong p,q;
        if (sscanf(line,"%u %u %u %27s %lx %lx",&seed,&id,&bits,hex,&p,&q)!=6 || mpz_set_str(n,hex,16) ||
            p>=q || !n_is_prime(p) || !n_is_prime(q) || (Word)p*q!=word_from_mpz(n) || mpz_sizeinbase(n,2)!=bits ||
            bits<72 || bits>104) abort();
        Sample times[N_SPEC][REPS];
        Answer first[N_SPEC];
        for (unsigned rep=0;rep<=REPS;++rep) {
            for (unsigned slot=0;slot<N_SPEC;++slot) {
                unsigned m=(row+rep+((row+rep)%2?N_SPEC-slot:slot))%N_SPEC;
                Answer warm,a;
#ifdef ADIC_SENSITIVITY
                conditioning_call=1;
                trial(n,bits,(rep+m+row)%2 ? CLASSICAL_IDX : DISABLED_IDX,&warm,0,NULL);
                conditioning_call=0;
#else
                trial(n,bits,CLASSICAL_IDX,&warm,0,NULL);
#endif
                Sample s=trial(n,bits,m,&a,0,NULL);
                if (a.p!=p || a.q!=q || warm.p!=p || warm.q!=q) abort();
                if (!rep) first[m]=a;
                else {
                    if (first[m].fallback!=a.fallback) abort();
                    times[m][rep-1]=s;
                }
            }
        }
        for (unsigned m=0;m<N_SPEC;++m) {
            Audit audit;
            Answer a;
            trial(n,bits,m,&a,1,&audit);
            if (a.p!=p || a.q!=q || a.fallback!=first[m].fallback) abort();
            printf("%u\t%u\t%u\t%s\t%s\t%lx\t%lx\t%u\t%u\t",seed,id,bits,hex,specs[m].name,a.p,a.q,a.fallback,
                   specs[m].service==ADIC || specs[m].service==CLASSICAL ? lp_observed : 0);
            print_audit(audit);
            for (unsigned clock=0;clock<2;++clock) {
                putchar('\t');
                for (unsigned r=0;r<REPS;++r)
                    printf("%s%" PRIu64,r?",":"",clock?times[m][r].cpu:times[m][r].wall);
            }
            putchar('\n');
        }
        ++row;
        if (fflush(stdout)) abort();
    }
    mpz_clear(n);
    for (unsigned v=0;v<2;++v) {
        kernels[0][v].destroy(kernels[0][v].ctx);
        reference[v].destroy(reference[v].ctx);
        patched[v].destroy(patched[v].ctx);
#ifdef ADIC_SENSITIVITY
        silent[v].destroy(silent[v].ctx);
        for (unsigned j=0;j<2;++j) conditioning[j][v].destroy(conditioning[j][v].ctx);
#endif
    }
    back_clear();
    return !row || ferror(stdin) || ferror(stdout);
}
