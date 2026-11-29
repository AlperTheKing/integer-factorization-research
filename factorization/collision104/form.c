#include "form.h"
#include <math.h>
#include <stdatomic.h>
#include <stdlib.h>

enum { NPRIMES=6, PHASES=9+25+49+121+169+289 };
static const unsigned moduli[NPRIMES]={3,5,7,11,13,17};
static struct {
    uint64_t dyadic[128][2], odd[PHASES];
    unsigned start[NPRIMES];
} tables;
static atomic_uint state;

size_t form_init(void)
{
    if (atomic_load_explicit(&state,memory_order_acquire)!=2) {
        unsigned initial=0;
        if (atomic_compare_exchange_strong(&state,&initial,1)) {
            unsigned char sq128[128]={0};
            for (unsigned x=0;x<128;++x) sq128[x*x%128]=1;
            for (unsigned n=1;n<128;n+=2)
                for (unsigned par=0;par<2;++par)
                    for (unsigned j=0;j<64;++j) {
                        unsigned z=par+2*j;
                        if (sq128[(n+z*z)%128]) tables.dyadic[n][par]|=UINT64_C(1)<<j;
                    }
            unsigned offset=0;
            for (unsigned i=0;i<NPRIMES;++i) {
                unsigned p=moduli[i];
                tables.start[i]=offset;
                unsigned char sq[17]={0};
                for (unsigned x=0;x<p;++x) sq[x*x%p]=1;
                for (unsigned n=0;n<p;++n) for (unsigned z=0;z<p;++z) {
                    uint64_t bits=0;
                    for (unsigned j=0;j<64;++j) {
                        unsigned w=z+2*j;
                        if (sq[(n+w*w)%p]) bits|=UINT64_C(1)<<j;
                    }
                    tables.odd[offset+n*p+z]=bits;
                }
                offset+=p*p;
            }
            if (offset!=PHASES) abort();
            atomic_store_explicit(&state,2,memory_order_release);
        } else {
            while (atomic_load_explicit(&state,memory_order_acquire)!=2) {}
        }
    }
    return sizeof(tables)+sizeof(state);
}

static uint64_t floor_sqrt(FormWord n)
{
    uint64_t x=(uint64_t)sqrt((double)n);
    while ((FormWord)x*x>n) --x;
    while ((FormWord)(x+1)*(x+1)<=n) ++x;
    return x;
}

/* Search differences d=ceil(sqrt(4n))-2+j, zero <= j < terms.
   For odd n, any true difference satisfies d = n-1 (mod 4). */
FormWord form_split(FormWord n,unsigned terms,uint64_t *tested)
{
    if (n<=1 || n>>104 || !(n&1)) abort();
    if (tested) *tested=0;
    if (!terms) return 0;
    form_init();
    uint64_t lo=floor_sqrt(4*n-1)-1, end=lo+terms;
    uint64_t d=lo+(((uint64_t)n-1-lo)&3);
    if (d>=end) return 0;
    uint64_t z=d/2, count=(end-d+3)/4;
    unsigned shift=(z/2)%64;
    uint64_t mask=tables.dyadic[(unsigned)n%128][z%2];
    mask=(mask>>shift)|(mask<<((-shift)&63));
    const uint64_t *rows[NPRIMES];
    unsigned phase[NPRIMES];
    for (unsigned i=0;i<NPRIMES;++i) {
        unsigned p=moduli[i];
        rows[i]=tables.odd+tables.start[i]+(unsigned)(n%p)*p;
        phase[i]=z%p;
    }
    for (;;) {
        uint64_t bits=mask;
        for (unsigned i=0;i<NPRIMES;++i) bits&=rows[i][phase[i]];
        if (count<64) bits&=(UINT64_C(1)<<count)-1;
        while (bits) {
            unsigned bit=(unsigned)__builtin_ctzll(bits);
            bits&=bits-1;
            uint64_t t=z+2*bit;
            FormWord rad=n+(FormWord)t*t;
            if (tested) ++*tested;
            uint64_t s=floor_sqrt(rad);
            if ((FormWord)s*s==rad && s>t+1) {
                uint64_t factor=s-t;
                if ((FormWord)factor*(s+t)!=n) abort();
                return factor;
            }
        }
        if (count<=64) return 0;
        z+=128;
        count-=64;
        for (unsigned i=0;i<NPRIMES;++i) {
            unsigned p=moduli[i];
            phase[i]+=128%p;
            if (phase[i]>=p) phase[i]-=p;
        }
    }
}
