#include "paired.h"
#include <inttypes.h>
#include <stdio.h>

static unsigned gcd_unsigned(unsigned a,unsigned b)
{
    while (b) { unsigned next=a%b; a=b; b=next; }
    return a;
}

int main(void)
{
    uint64_t checked=0,polynomials=0;
    enum { LENGTH=173 };
    pair_counting=1;
#ifdef PAIR_REFINED
    pair_bits=4;
    pair_recip=1;
    for (uint32_t q=2;q<(1u<<20);q+=7) {
        uint64_t m=UINT64_MAX/q;
        uint64_t cases[]={0,1,q-1,q,q+1,(uint64_t)q*q,INT64_MAX,UINT64_MAX-1,UINT64_MAX};
        for (unsigned j=0;j<sizeof(cases)/sizeof(*cases);++j) {
            if (pair_mod(cases[j],m,q)!=cases[j]%q) abort();
            int64_t value=(int64_t)cases[j];
            int64_t rem=value%(int64_t)q;
            if (pair_signed_mod(value,m,q)!=(unsigned)(rem<0 ? rem+q : rem)) abort();
        }
        int64_t low=INT64_MIN%(int64_t)q;
        if (pair_signed_mod(INT64_MIN,m,q)!=(unsigned)(low ? low+q : low)) abort();
    }
#endif
    for (unsigned mode=PAIR_16;mode<=PAIR_UNIFORM;++mode)
        for (unsigned q=3;q<=71;q+=2) for (unsigned root=0;root<q;++root) {
            PairCache cache={0};
            pair_mode=mode;
#ifdef PAIR_REFINED
            pair_cap=mode==PAIR_16 ? 16 : 64;
#endif
            if (pair_targeted()) pair_store(&cache,q,root);
            for (unsigned t=0;t<9;++t) {
                uint64_t a=(t%3==0) ? q : 2u+q*(uint64_t)(t/3);
                int64_t b=(int64_t)(t+130)*q+root+17;
                if (t&1) b=-b;
                uint8_t sv[LENGTH],original[LENGTH];
                unsigned disp=70+t,weight=1+t;
                for (unsigned j=0;j<LENGTH;++j) original[j]=sv[j]=(uint8_t)(91+j*7+t);
                pair_mark(&cache,sv,LENGTH,a,b,disp,weight);
                for (unsigned j=0;j<LENGTH;++j) {
                    int64_t x=(int64_t)j-disp-(mode==PAIR_SHIFT ? q/2 : 0);
                    int64_t y=((int64_t)a*x+b)%(int64_t)q;
                    if (y<0) y+=q;
                    unsigned eligible=mode==PAIR_UNIFORM ||
                        (gcd_unsigned((unsigned)a,q)==1 && ((unsigned)y==root || (unsigned)y==(q-root)%q));
                    unsigned added=eligible && original[j]<128 && (mode==PAIR_ALL || original[j]>=128-4*weight);
                    if (sv[j]!=(added ? original[j]|128u : original[j]) || pair_added(j)!=added) abort();
                    ++checked;
                }
                ++polynomials;
            }
        }
    /* The native caller sees each admitted cofactor only at its first occurrence. */
    PairCache cache={0};
    pair_mode=PAIR_16;
#ifdef PAIR_REFINED
    pair_cap=16;
#endif
    for (unsigned step=0;step<173;++step) {
        unsigned q=101+(step*29)%173;
        if (pair_accepts(&cache,q)) pair_store(&cache,q,q/2);
    }
    unsigned seen=0;
    for (unsigned j=0;j<cache.count;++j) {
        unsigned x=cache.roots[j].q-101;
        if (x>=16 || (seen&(1u<<x))) abort();
        seen|=1u<<x;
    }
    if (seen!=65535) abort();
    printf("polynomials=%" PRIu64 " bytes_checked=%" PRIu64 " smallest_cache=pass cache_bytes=%zu\n",polynomials,checked,sizeof(PairCache));
    return 0;
}
