/* Untimed observer for the actual CF rows before insertion into the joint matrix. */
#include "fused.h"
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>

static void hexword(FusedWord x)
{
    uint64_t hi=(uint64_t)(x>>64),lo=(uint64_t)x;
    if (hi) printf("%" PRIx64 "%016" PRIx64,hi,lo);
    else printf("%" PRIx64,lo);
}

void fused_seed_observe(unsigned step,FusedWord x,int negative,uint64_t magnitude,unsigned residual)
{
    printf("%u ",step);
    hexword(x);
    printf(" %s%" PRIu64 " %u\n",negative ? "-" : "",magnitude,residual);
}

int main(void)
{
    uint64_t hi,lo;
    unsigned k,cap,count;
    while (scanf("%" SCNx64 "%" SCNx64 "%u%u%u",&hi,&lo,&k,&cap,&count)==5) {
        unsigned *base=calloc(count,sizeof(*base));
        if (!base) abort();
        for (unsigned i=0;i<count;++i) if (scanf("%u",base+i)!=1) abort();
        FusedWord n=((FusedWord)hi<<64)|lo;
        printf("I ");hexword(n);printf(" %u\n",cap);
        FusedWord d=fused_begin(n,k,base,count,cap,1);
        printf("E %u %u ",fused_seed_steps(),fused_seed_rows());hexword(d);putchar('\n');
        free(base);
        fused_end();
    }
    return ferror(stdin) || ferror(stdout);
}
