#include "bsgs.c"
#include <gmp.h>
#include <inttypes.h>
#include <stdio.h>

static uint64_t rng=UINT64_C(0x2ea601c49dd203e7);
static uint64_t draw(void)
{
    rng^=rng<<13; rng^=rng>>7; rng^=rng<<17;
    return rng;
}
static void put(mpz_t out, Word n)
{
    uint64_t t[2]={(uint64_t)n,(uint64_t)(n>>64)};
    mpz_import(out,2,-1,sizeof(uint64_t),0,0,t);
}
static int prime(unsigned n)
{
    for (unsigned k=2;k*k<=n;++k) if (!(n%k)) return 0;
    return n>=2;
}
int main(void)
{
    size_t bytes=bsgs_init();
    if (bytes!=bsgs_init()) abort();
    unsigned short_tests=0, alias_paths[2]={0}, bounds=0, arithmetic=0;
    for (unsigned p=3;p<100;p+=2) if (prime(p))
        for (unsigned q=p+2;q<160;q+=2) if (prime(q)) {
            Word n=p*q;
            unsigned z=p+q-(unsigned)(1+root(4*n-1));
            const unsigned limits[]={0,1,2,z,z+1,z+2,1000,65536};
            for (unsigned j=0;j<sizeof(limits)/sizeof(*limits);++j)
                for (unsigned w=0;w<2;++w) {
                    BsgsStats s;
                    Word d=bsgs_split(n,limits[j],w,&s);
                    if (d!=(z<limits[j] ? p : 0) || s.offset!=(d ? z : UINT32_MAX)) abort();
                    if (d && s.square_tests>1) ++alias_paths[w];
                    ++short_tests;
                }
        }
    if (!alias_paths[0] || !alias_paths[1]) abort();
    for (unsigned p=3;p<251;p+=2) if (prime(p)) for (unsigned w=0;w<2;++w) {
        if (bsgs_split(p,65536,w,NULL)) abort();
        ++bounds;
    }
    mpz_t n0,x0,y0,oracle,actual,t;
    mpz_inits(n0,x0,y0,oracle,actual,t,NULL);
    for (unsigned bits=3;bits<=104;++bits) for (unsigned i=0;i<32;++i) {
        Word mask=((Word)1<<bits)-1;
        Word n=((((Word)draw()<<64)|draw())&mask)|((Word)1<<(bits-1))|1;
        Word x=(((Word)draw()<<64)|draw())%n;
        Word y=(((Word)draw()<<64)|draw())%n;
        uint64_t inv=1;
        for (unsigned j=0;j<6;++j) inv*=2-(uint64_t)n*inv;
        Mod m={n,-inv};
        put(n0,n); put(x0,x); put(y0,y);
        Word one=(-n)%n;
        put(actual,mul(&m,x,y));
        mpz_mul_2exp(actual,actual,128); mpz_mod(actual,actual,n0);
        mpz_mul(oracle,x0,y0); mpz_mod(oracle,oracle,n0);
        if (mpz_cmp(actual,oracle)) abort();
        unsigned gap=(unsigned)(draw()%1441);
        put(actual,divide_gap(&m,x,gap)); mpz_mul_2exp(actual,actual,gap); mpz_mod(actual,actual,n0);
        if (mpz_cmp(actual,x0)) abort();
        mpz_set_ui(t,2); mpz_powm(oracle,t,y0,n0);
        put(actual,power_two(&m,one,y,0)); mpz_mul_2exp(oracle,oracle,128);
        mpz_mod(oracle,oracle,n0);
        if (mpz_cmp(actual,oracle)) abort();
        put(actual,power_two(&m,one,y,1)); mpz_mul(actual,actual,oracle); mpz_mod(actual,actual,n0);
        mpz_set_ui(t,1); mpz_mul_2exp(t,t,256); mpz_mod(t,t,n0);
        if (mpz_cmp(actual,t)) abort();
        ++arithmetic;
    }
    /* Independently choose two 52-bit primes near the largest input and
       test both maximum-range paths. */
    mpz_set_ui(n0,1); mpz_mul_2exp(n0,n0,52); mpz_sub_ui(n0,n0,1000);
    mpz_nextprime(n0,n0); uint64_t p=mpz_get_ui(n0);
    mpz_add_ui(n0,n0,200); mpz_nextprime(n0,n0); uint64_t q=mpz_get_ui(n0);
    for (unsigned w=0;w<2;++w)
        if (bsgs_split((Word)p*q,1u<<28,w,NULL)!=p) abort();
    mpz_clears(n0,x0,y0,oracle,actual,t,NULL);
    printf("shared_bytes=%zu small_semiprime_cases=%u small_prime_cases=%u aliases_before_valid=%u,%u GMP_arithmetic_cases=%u\n",
           bytes,short_tests,bounds,alias_paths[0],alias_paths[1],arithmetic);
    return 0;
}
