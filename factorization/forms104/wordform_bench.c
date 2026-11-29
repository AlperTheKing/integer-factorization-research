/* Matched composition/square chains; setup and output verification outside brackets. */
#include "wordform.h"
#include <flint/ulong_extras.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#ifdef __APPLE__
#include <mach/mach_time.h>
static mach_timebase_info_data_t tb;
#endif

void short_square(WfForm *,const WfForm *);
void short_compose(WfForm *,const WfForm *,const WfForm *);
enum { REPS=6, STEPS=128 };

static uint64_t now(clockid_t clock)
{
#ifdef __APPLE__
    if (clock==CLOCK_MONOTONIC) return (uint64_t)(((__uint128_t)mach_absolute_time()*tb.numer)/tb.denom);
#endif
    struct timespec t;
    if (clock_gettime(clock,&t)) abort();
    return (uint64_t)t.tv_sec*1000000000u+(uint64_t)t.tv_nsec;
}

static void chain(unsigned method,WfForm *x,WfForm *y,qfb_t fx,qfb_t fy,
                  qfb_t tmp,fmpz_t D,fmpz_t L)
{
    for (unsigned i=0;i<STEPS;++i) {
        if (method==0) {
            if (i%4==3) {
                qfb_nucomp(tmp,fx,fy,D,L);
                qfb_set(fy,fx);
            } else qfb_nudupl(tmp,fx,D,L);
            qfb_reduce(fx,tmp,D);
        } else if (i%4==3) {
            WfForm prev=*x;
            if (method==1) wordform_compose(x,x,y);
            else short_compose(x,x,y);
            *y=prev;
        } else if (method==1) wordform_square(x,x);
        else short_square(x,x);
    }
}

int main(void)
{
#ifdef __APPLE__
    if (mach_timebase_info(&tb) != KERN_SUCCESS || !tb.denom) abort();
#endif
    fmpz_t D,L,p;
    fmpz_init(D);
    fmpz_init(L);
    fmpz_init(p);
    qfb_t first,second,fx,fy,tmp;
    qfb_init(first); qfb_init(second); qfb_init(fx); qfb_init(fy); qfb_init(tmp);
    char line[192], hex[28];
    if (!fgets(line,sizeof(line),stdin)) return 2;
    puts("seed\tid\tbits\tn_hex\tmethod\twall_ns\tcpu_ns");
    unsigned count=0;
    while (fgets(line,sizeof(line),stdin)) {
        unsigned seed,id,bits;
        if (sscanf(line,"%u %u %u %27s",&seed,&id,&bits,hex)!=4 || fmpz_set_str(D,hex,16)) abort();
        if (fmpz_fdiv_ui(D,4)!=3) fmpz_mul_2exp(D,D,2);
        fmpz_root(L,D,4);
        fmpz_neg(D,D);
        ulong prime=3;
        for (unsigned which=0;which<2;++which) {
            do {
                fmpz_set_ui(p,prime);
                prime=n_nextprime(prime,1);
            } while (fmpz_kronecker(D,p)!=1);
            qfb *base=which ? second:first;
            qfb_prime_form(base,D,p);
            qfb_reduce(base,base,D);
        }
        qfb_set(fx,first);
        qfb_set(fy,second);
        WfForm x,y,expected;
        chain(0,&x,&y,fx,fy,tmp,D,L);
        wordform_import(&expected,fx);
        uint64_t wall[3][REPS],cpu[3][REPS];
        for (int r=-1;r<REPS;++r) {
            for (unsigned slot=0;slot<3;++slot) {
                unsigned m=(count+6+(unsigned)(r+1)+(id%2 ? 3-slot:slot))%3;
                wordform_import(&x,first);
                wordform_import(&y,second);
                qfb_set(fx,first);
                qfb_set(fy,second);
                uint64_t w=now(CLOCK_MONOTONIC),c=now(CLOCK_THREAD_CPUTIME_ID);
                chain(m,&x,&y,fx,fy,tmp,D,L);
                c=now(CLOCK_THREAD_CPUTIME_ID)-c;
                w=now(CLOCK_MONOTONIC)-w;
                if (!m) wordform_import(&x,fx);
                if (x.a!=expected.a || x.b!=expected.b || x.c!=expected.c) abort();
                if (r>=0) {wall[m][r]=w;cpu[m][r]=c;}
            }
        }
        const char *names[]={"FLINT","word-classical","word-short"};
        for (unsigned m=0;m<3;++m) {
            printf("%u\t%u\t%u\t%s\t%s\t",seed,id,bits,hex,names[m]);
            for (unsigned j=0;j<REPS;++j) printf("%s%" PRIu64,j ? "," : "",wall[m][j]);
            putchar('\t');
            for (unsigned j=0;j<REPS;++j) printf("%s%" PRIu64,j ? "," : "",cpu[m][j]);
            putchar('\n');
        }
        ++count;
    }
    qfb_clear(tmp); qfb_clear(fy); qfb_clear(fx); qfb_clear(second); qfb_clear(first);
    fmpz_clear(p); fmpz_clear(L); fmpz_clear(D);
    return ferror(stdin) || !count || fflush(stdout);
}
