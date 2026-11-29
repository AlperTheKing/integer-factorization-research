/* Independent cyclic-order oracle for every tested bound and depth. */
#include "stage.h"
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>

static void verify(int ok,int line)
{
    if (!ok) { fprintf(stderr,"stage_check.c:%d: check failed\n",line); abort(); }
}
#define require(ok) verify((ok),__LINE__)

static unsigned gcd_ui(unsigned a, unsigned b)
{
    while (b) { unsigned r=a%b; a=b; b=r; }
    return a;
}

/* Remove the known odd stage-1 prime powers directly from the order. */
static unsigned residual(unsigned order, unsigned B)
{
    for (unsigned p=3;p<=B;p+=2) {
        int prime=1;
        for (unsigned j=3;j*j<=p;j+=2) if (p%j==0) prime=0;
        if (!prime) continue;
        unsigned power=p;
        while (power <= B/p) power*=p;
        order/=gcd_ui(order,power);
    }
    return order;
}

static FsWord full_word(const fmpz_t n)
{
    ulong hi,lo;
    fmpz_get_uiui(&hi,&lo,n);
    return ((FsWord)hi<<64)|lo;
}

static unsigned cycle(FsWord n, fmpz_t d, qfb_t seed, FsWord *ambiguous)
{
    qfb_t cur,tmp;
    qfb_init(cur); qfb_init(tmp);
    qfb_set(cur,seed);
    fmpz_t l;
    fmpz_init(l); fmpz_abs(l,d);
    FsWord absD=full_word(l);
    fmpz_root(l,l,4);
    *ambiguous=0;
    unsigned order=1;
    while (!qfb_is_principal_form(cur,d)) {
        qfb_nucomp(tmp,cur,seed,d,l);
        qfb_reduce(tmp,tmp,d);
        if (fmpz_is_zero(cur->b) || fmpz_equal(cur->a,cur->b) || fmpz_equal(cur->a,cur->c)) {
            /* Reconstruct possible factorizations of |D| and intersect both parts with n. */
            FsWord c=full_word(cur->c),a=full_word(cur->a), b=full_word(cur->b);
            FsWord u=fmpz_is_zero(cur->b) ? a : a==b ? a : 2*a-b;
            FsWord v=absD/u;
            require(u*v==absD);
            if (!b) v=c;
            FsWord g=n,r=u;
            while (r) { FsWord t=g%r;g=r;r=t; }
            if (g==1 || g==n) {
                g=n; r=v; while (r) { FsWord t=g%r;g=r;r=t; }
            }
            *ambiguous=(g>1 && g<n) ? g : 0;
        }
        qfb_set(cur,tmp);
        require(++order<2000);
    }
    fmpz_clear(l); qfb_clear(cur); qfb_clear(tmp);
    return order;
}

static uint64_t tiny(void)
{
    qfb_t seed;
    fmpz_t D;
    qfb_init(seed); fmpz_init(D);
    uint64_t tests=0,productive=0,ambiguous_dead=0;
    for (unsigned n=3;n<512;n+=2)
        for (unsigned k=1;k<8;k+=2)
            for (unsigned gen=0;gen<2;++gen) {
                unsigned chosen;
                FsWord direct=fs_generator(n,k,gen,D,seed,&chosen), factor=0;
                unsigned ord=direct ? 1 : cycle(n,D,seed,&factor);
                require(direct || (chosen && qfb_is_reduced(seed) && qfb_is_primitive(seed)));
                if (!direct && !(ord&1) && !factor) ++ambiguous_dead;
                for (unsigned b=32;b<=128;b*=4)
                    for (unsigned cap=0;cap<3;++cap)
                        for (unsigned s=0;s<=1;++s) {
                            unsigned depth=cap==0 ? 0 : cap==1 ? 6 : 64;
                            unsigned rem=residual(ord,b);
                            unsigned two=(unsigned)__builtin_ctz(rem), odd=rem>>two;
                            unsigned projected=two>depth ? odd<<(two-depth) : odd;
                            int success=two && two-1<=depth && (odd==1 || (s && projected<=1024));
                            FsWord expected=direct ? direct : success ? factor : 0;
                            FsStats st[2];
                            for (unsigned engine=0;engine<=1;++engine) {
                                FsWord found=fs_split_depth(n,k,gen,b,1024*s,engine,depth,&st[engine]);
                                require(found==expected);
                                require(st[engine].split_prime==chosen);
                                ++tests;
                                productive+=found!=0;
                            }
                            require(st[0].squares==st[1].squares &&
                                    st[0].compositions==st[1].compositions &&
                                    st[0].stage2_exponent==st[1].stage2_exponent);
                        }
            }
    fmpz_clear(D); qfb_clear(seed);
    require(ambiguous_dead && productive);
    printf("%" PRIu64 " small stage outcomes, %" PRIu64 " proper splits, "
           "%" PRIu64 " seeded even-order subgroups with unproductive involution.\n",
           tests,productive,ambiguous_dead);
    return tests;
}

static void fixtures(void)
{
    const struct { char *p,*q; unsigned d; } cases[]={
        {"7625597485097","22876792454851",27},
        {"1853020188852823","5559060566554541",32},
        {"549755814043","1801135073808175409",37},
        {"524453","957197316922470117835879",49}
    };
    fmpz_t P,Q,S;
    fmpz_init(P); fmpz_init(Q); fmpz_init(S);
    for (unsigned i=0;i<4;++i) {
        require(fmpz_set_str(P,cases[i].p,10)==0 && fmpz_is_prime(P));
        require(fmpz_set_str(Q,cases[i].q,10)==0 && fmpz_is_prime(Q));
        FsWord p=full_word(P),q=full_word(Q),n=p*q;
        fmpz_set_ui(S,3); fmpz_pow_ui(S,S,cases[i].d);
        require(4*full_word(S)==p+q && n>p+q && (n&3)==3);
        fmpz_t D;
        qfb_t g;
        fmpz_init(D); qfb_init(g);
        unsigned prime;
        require(!fs_generator(n,1,0,D,g,&prime) && prime==3);
        FsWord divisor;
        unsigned order=cycle(n,D,g,&divisor);
        require(order==2*cases[i].d && (divisor==p || divisor==q));
        for (unsigned B=32;B<=128;B*=4)
            for (unsigned s=0;s<2;++s)
                for (unsigned depth=0;depth<=6;++depth)
                    for (unsigned engine=0;engine<2;++engine) {
                        unsigned rem=residual(order,B);
                        unsigned two=(unsigned)__builtin_ctz(rem),odd=rem>>two;
                        int split=two-1<=depth && (odd==1 || s);
                        FsStats st;
                        FsWord out=fs_split_depth(n,1,0,B,1024*s,engine,depth,&st);
                        require(out==(split ? divisor : 0));
                    }
        printf("Certified %u-bit positive fixture, split prime 3, exact order %u.\n",
               128u-(unsigned)__builtin_clzll((uint64_t)(n>>64)),order);
        fmpz_clear(D); qfb_clear(g);
    }
    fmpz_clear(P); fmpz_clear(Q); fmpz_clear(S);
}

int main(void)
{
    (void)tiny();
    fixtures();
    return 0;
}
