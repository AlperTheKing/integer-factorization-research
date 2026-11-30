/* Cache and disabled share one context, with an identical preceding call. */
#define main native_four_way_main
#include "native_bench.c"
#undef main

int main(void)
{
    for (int v=0;v<2;++v) {
        kernels[2][v].context = kernels[2][v].create();
        if (!kernels[2][v].context) abort();
        kernels[3][v].context = kernels[2][v].context;
    }
    char line[256],hex[32];
    mpz_t n,product;
    mpz_inits(n,product,NULL);
    if (!fgets(line,sizeof(line),stdin)) return 2;
    puts("seed\tid\tbits\tmethod\twall_ns\tcpu_ns");
    unsigned row=0;
    while (fgets(line,sizeof(line),stdin)) {
        unsigned seed,id,bits;
        unsigned long p,q;
        if (sscanf(line,"%u %u %u %31s %lx %lx",&seed,&id,&bits,hex,&p,&q)!=6 ||
            mpz_set_str(n,hex,16) || bits<72 || bits>104 || mpz_sizeinbase(n,2)!=bits) abort();
        mpz_set_ui(product,p);
        mpz_mul_ui(product,product,q);
        if (mpz_cmp(product,n)!=0) abort();
        for (int m=2;m<4;++m) run(n,bits,m,p,q);
        uint64_t wall[2][REPS],cpu[2][REPS];
        for (int rep=0;rep<REPS;++rep) for (int slot=0;slot<2;++slot) {
            int j=(row+rep+slot)%2;
            run(n,bits,2,p,q);
            uint64_t w=now(CLOCK_MONOTONIC),c=now(CLOCK_THREAD_CPUTIME_ID);
            run(n,bits,2+j,p,q);
            cpu[j][rep]=now(CLOCK_THREAD_CPUTIME_ID)-c;
            wall[j][rep]=now(CLOCK_MONOTONIC)-w;
        }
        for (int j=0;j<2;++j) {
            printf("%u\t%u\t%u\t%s\t",seed,id,bits,names[2+j]);
            samples(wall[j]); putchar('\t'); samples(cpu[j]); putchar('\n');
        }
        ++row;
    }
    mpz_clears(n,product,NULL);
    for (int v=0;v<2;++v) kernels[2][v].destroy(kernels[2][v].context);
    return row ? 0 : 2;
}
