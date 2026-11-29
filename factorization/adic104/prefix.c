#define main multiplier_main
#include "../lp104/multiplier.c"
#undef main
#include "prefix.h"

unsigned prefix_stage, prefix_remaining, prefix_attempts, prefix_polys;
uint64_t prefix_positions, prefix_digest;
DECLARE_KERNEL(pf_kmpqs1);
DECLARE_KERNEL(pf_kmpqs3);
DECLARE_KERNEL(pfa_kmpqs1);
DECLARE_KERNEL(pfa_kmpqs3);
enum { PF_MODES = 4 };
static const char *names[] = {"classical", "setup", "polynomials", "paint"};
/* Distinct contexts for each warmed path, shared library code. */
static Kernel short_paths[3][2] = {
    {INSTANCE(pf_kmpqs1),INSTANCE(pf_kmpqs3)}, {INSTANCE(pf_kmpqs1),INSTANCE(pf_kmpqs3)},
    {INSTANCE(pf_kmpqs1),INSTANCE(pf_kmpqs3)}
};
static Kernel audit_paths[2] = {INSTANCE(pfa_kmpqs1),INSTANCE(pfa_kmpqs3)};

typedef struct {uint64_t wall,cpu;} Elapsed;

static void run_short(Kernel *path,mpz_t n)
{
    mpz_t *parts = NULL;
    if (path->run(path->ctx,n,104,&parts) != PREFIX_STATUS || parts != NULL) abort();
}

static Elapsed run_timed(unsigned m,mpz_t n,unsigned bits,unsigned stop,unsigned long p,unsigned long q)
{
    Answer answer;
    unsigned v = bits > KMPQS1_MAX_BITS;
    lp_policy = 1;
    lp_observed = 0;
    prefix_remaining = stop;
    prefix_stage = m ? m-1 : 0;
    uint64_t c = nanos(CLOCK_THREAD_CPUTIME_ID), w = nanos(CLOCK_MONOTONIC);
    if (m) run_short(&short_paths[m-1][v],n);
    else answer = complete(n,bits,1);
    Elapsed elapsed = {nanos(CLOCK_MONOTONIC)-w, nanos(CLOCK_THREAD_CPUTIME_ID)-c};
    if (!m && (answer.p != p || answer.q != q || answer.fallback)) abort();
    if (m && prefix_remaining != (m==1 ? stop : 0)) abort();
    return elapsed;
}

int main(void)
{
#ifdef __APPLE__
    if (mach_timebase_info(&tb) != KERN_SUCCESS) abort();
#endif
    for (unsigned v=0; v<2; ++v) {
        kernels[1][v].ctx = kernels[1][v].create();
        audit_paths[v].ctx = audit_paths[v].create();
        if (!kernels[1][v].ctx || !audit_paths[v].ctx) abort();
        for (unsigned m=0; m<3; ++m)
            if (!(short_paths[m][v].ctx = short_paths[m][v].create())) abort();
    }
    char line[256],hex[28];
    unsigned row = 0;
    mpz_t n;
    mpz_init(n);
    puts("seed\tid\tbits\tn_hex\tmethod\ttarget\tattempts\tpolys\tpositions\tk\tdigest\twall_ns\tcpu_ns");
    if (!fgets(line,sizeof(line),stdin)) abort();
    while (fgets(line,sizeof(line),stdin)) {
        unsigned seed,id,bits,stop,expected_k;
        unsigned long p,q;
        uint64_t positions, expected_hash;
        if (sscanf(line,"%u %u %u %27s %lx %lx %u %" SCNu64 " %u %" SCNx64,
                   &seed,&id,&bits,hex,&p,&q,&stop,&positions,&expected_k,&expected_hash)!=10 ||
            mpz_set_str(n,hex,16) || mpz_sizeinbase(n,2)!=bits || bits<72 || bits>104 || !stop) abort();
        Elapsed samples[PF_MODES][REPS];
        for (unsigned rep=0;rep<REPS;++rep) {
            for (unsigned slot=0;slot<PF_MODES;++slot) {
                unsigned m = (row+rep+((row+rep)%2 ? PF_MODES-slot : slot)) % PF_MODES;
                run_timed(m,n,bits,stop,p,q);
                samples[m][rep]=run_timed(m,n,bits,stop,p,q);
                if (lp_observed != expected_k) abort();
            }
        }
        for (unsigned m=0;m<PF_MODES;++m) {
            prefix_digest=UINT64_C(14695981039346656037);
            prefix_attempts=prefix_polys=prefix_positions=0;
            if (m) {
                prefix_stage=m-1;
                prefix_remaining=stop;
                lp_policy=1;
                lp_observed=0;
                run_short(&audit_paths[bits>KMPQS1_MAX_BITS],n);
                if (lp_observed!=expected_k || !prefix_attempts || (m==1 && prefix_attempts!=1)) abort();
                if (m>1 && (prefix_polys!=stop || prefix_positions!=positions || prefix_digest!=expected_hash)) abort();
            }
            printf("%u\t%u\t%u\t%s\t%s\t%u\t%u\t%u\t%" PRIu64 "\t%u\t%016" PRIx64,
                   seed,id,bits,hex,names[m],stop,prefix_attempts,prefix_polys,prefix_positions,expected_k,prefix_digest);
            for (unsigned clock=0;clock<2;++clock) {
                putchar('\t');
                for (unsigned j=0;j<REPS;++j)
                    printf("%s%" PRIu64,j ? "," : "",clock ? samples[m][j].cpu : samples[m][j].wall);
            }
            putchar('\n');
        }
        if (fflush(stdout)) abort();
        ++row;
    }
    for (unsigned v=0;v<2;++v) {
        kernels[1][v].destroy(kernels[1][v].ctx);
        audit_paths[v].destroy(audit_paths[v].ctx);
        for (unsigned m=0;m<3;++m) short_paths[m][v].destroy(short_paths[m][v].ctx);
    }
    mpz_clear(n);
    return ferror(stdin)||row==0;
}
