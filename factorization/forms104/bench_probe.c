/* Independent diagnostic run, separate from full-service timings. */
#include "bench.h"
#include "stage.h"
#include "mix.h"
#include <inttypes.h>
#include <stdio.h>
#include <string.h>
#include <time.h>

static uint64_t ns(void)
{
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC,&t)) abort();
    return (uint64_t)t.tv_sec*UINT64_C(1000000000)+(uint64_t)t.tv_nsec;
}

static void record(Word n, Word r, unsigned branch)
{
    Word d=0;
    uint64_t elapsed=0;
    if (r) {
        uint64_t start=ns();
        if (branch < FORM_PATHS) d=bench_try(r,branch);
        else if (branch < 108) {
            unsigned j=branch-100;
            d=fs_split(r,1+2*(j/2),j%2,32,0,1,NULL);
        } else {
            d=fs_mix(r,1+2*(branch-200),NULL);
        }
        elapsed=ns()-start;
        if (d && (d<=1 || d>=r || r%d || n%d)) abort();
    }
    printf("%" PRIx64 "%016" PRIx64 "\t%u\t%" PRIx64 "%016" PRIx64
           "\t%" PRIx64 "%016" PRIx64 "\t%" PRIu64 "\n",
           (uint64_t)(n>>64),(uint64_t)n,branch,(uint64_t)(r>>64),(uint64_t)r,
           (uint64_t)(d>>64),(uint64_t)d,elapsed);
}

int main(void)
{
    service_init();
    puts("n_hex\tbranch\tresidual_hex\tdivisor_hex\tstage_ns");
    char line[96], hex[28], trailing;
    unsigned extra;
    mpz_t z;
    mpz_init(z);
    while (fgets(line,sizeof(line),stdin)) {
        if (sscanf(line,"%27s %u %c",hex,&extra,&trailing)!=2 || extra>1 || mpz_set_str(z,hex,16)) abort();
        Word n=word_from_mpz(z),r=bench_residual(n);
        if (n<((Word)1<<71) || n>>104 || (r && n%r)) abort();
        for (unsigned path=0; path<FORM_PATHS; ++path) record(n,r,path);
        if (extra) {
            for (unsigned j=0; j<8; ++j) record(n,r,100+j);
            for (unsigned j=0; j<4; ++j) record(n,r,200+j);
        }
    }
    mpz_clear(z);
    service_clear();
    return ferror(stdin) || fflush(stdout) || ferror(stdout);
}
