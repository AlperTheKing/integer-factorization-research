#include "native_api.h"
#include "kmpqs.h"
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>

unsigned lp_policy=1,lp_observed;
#define KERNEL(name) void *name##_ctx_new(void); void name##_ctx_free(void *); \
    int name##_run(void *,mpz_t,size_t,mpz_t **); void name##_sizes(size_t[3])
KERNEL(check_kmpqs1);
KERNEL(check_kmpqs3);
#ifdef WIN_CHECK_REPLAY
void check_kmpqs1_schedule(void *,mpz_t);
void check_kmpqs3_schedule(void *,mpz_t);
#endif

int main(void)
{
    void *contexts[2]={check_kmpqs1_ctx_new(),check_kmpqs3_ctx_new()};
    if (!contexts[0] || !contexts[1]) abort();
#ifdef WIN_CHECK_REPLAY
    void *scratch[2]={check_kmpqs1_ctx_new(),check_kmpqs3_ctx_new()};
    if (!scratch[0] || !scratch[1]) abort();
#endif
    size_t sz[3];
    for (unsigned v=0;v<2;++v) {
        if (v) check_kmpqs3_sizes(sz); else check_kmpqs1_sizes(sz);
        printf("# kmpqs%u original_context=%zu production_context=%zu audit_context=%zu\n",
               v?3:1,sz[0],sz[1],sz[2]);
    }
    char line[256],nh[40];
    mpz_t n,product;
    mpz_inits(n,product,NULL);
    if (!fgets(line,sizeof(line),stdin)) return 2;
    puts("seed\tid\tbits\tn_hex\tmode\tdivisor\tstatus\tattempts\tpolys\tpositions\tfull_positions\tsurvivors\tchecked_bytes\tchecked_relations"
#ifdef WIN_CHECK_REPLAY
         "\tchecked_complements"
#endif
    );
    unsigned rows=0;
    while (fgets(line,sizeof(line),stdin)) {
        unsigned seed,id,bits;
        unsigned long p,q;
        if (sscanf(line,"%u %u %u %39s %lx %lx",&seed,&id,&bits,nh,&p,&q)!=6 || mpz_set_str(n,nh,16) ||
            bits!=mpz_sizeinbase(n,2) || bits<72 || bits>104) abort();
        mpz_set_ui(product,p); mpz_mul_ui(product,product,q);
        if (mpz_cmp(n,product)) abort();
#ifdef WIN_CHECK_REPLAY
        for (win_mode=4;win_mode<=5;++win_mode) {
            win_divisor=1u<<(2*((id+win_mode+seed)%3));
#else
        for (win_mode=1;win_mode<=3;++win_mode) {
            win_divisor=2u<<((id+win_mode+seed)%3);
#endif
            unsigned v=bits>KMPQS1_MAX_BITS;
            win_checked_bytes=win_checked_relations=0;
            win_checked_complements=0;
            win_stats=(WindowStats){0};
            mpz_t *parts=NULL;
            int status=v ? check_kmpqs3_run(contexts[v],n,104,&parts) :
                           check_kmpqs1_run(contexts[v],n,104,&parts);
            if (status==2) {
                unsigned long a=mpz_get_ui(parts[0]),b=mpz_get_ui(parts[1]);
                if (!(a==p && b==q) && !(a==q && b==p)) abort();
            } else if (status>0) abort();
            if (win_checked_bytes!=win_stats.positions || !win_stats.polys || !win_stats.attempts ||
                win_stats.positions>win_stats.full_positions || !win_checked_relations) abort();
#ifdef WIN_CHECK_REPLAY
            if (win_checked_complements>win_stats.polys) abort();
            if (v) check_kmpqs3_schedule(scratch[v],n); else check_kmpqs1_schedule(scratch[v],n);
#else
            if (win_stats.positions*win_divisor>win_stats.full_positions) abort();
#endif
            printf("%u\t%u\t%u\t%s\t%u\t%u\t%d\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64
                   "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64,seed,id,bits,nh,win_mode,win_divisor,status,
                   win_stats.attempts,win_stats.polys,win_stats.positions,win_stats.full_positions,
                   win_stats.survivors,win_checked_bytes,win_checked_relations);
#ifdef WIN_CHECK_REPLAY
            printf("\t%" PRIu64,win_checked_complements);
#endif
            putchar('\n');
        }
        ++rows;
    }
    mpz_clears(n,product,NULL);
    check_kmpqs1_ctx_free(contexts[0]); check_kmpqs3_ctx_free(contexts[1]);
#ifdef WIN_CHECK_REPLAY
    check_kmpqs1_ctx_free(scratch[0]); check_kmpqs3_ctx_free(scratch[1]);
#endif
    return !rows || ferror(stdin) || fflush(stdout) || ferror(stdout);
}
