#include "stage.h"
#include <math.h>
#include <stdatomic.h>
#include <stdlib.h>
#include <string.h>

enum { WHEEL=960, PLAN_COUNT=192, PRIME_COUNT=11, PMAX=37 };
static const unsigned primes[PRIME_COUNT]={3,5,7,11,13,17,19,23,29,31,37};
/* Each (prime, D mod prime) owns p masks indexed by starting phase. */
enum { PHASE_COUNT=9+25+49+121+169+289+361+529+841+961+1369 };
typedef struct { uint64_t bits[4]; unsigned stride,origin; } Plan;
static struct {
    /* next inclusive allowed wheel residue; wheel jumps use next[(a+1)%W]+1. */
    uint8_t wheel[WHEEL/4][WHEEL];
    uint8_t qr256[256],qr63[63],qr65[65];
    Plan plans[PLAN_COUNT],raw[64];
    uint64_t phase[PHASE_COUNT];
    unsigned bases[PRIME_COUNT];
    uint8_t inverse[PRIME_COUNT][25];
} tables;
static atomic_uint ready;

static unsigned gcd_small(unsigned a,unsigned b)
{
    while (b) { unsigned r=a%b; a=b; b=r; }
    return a;
}

static void squares(uint8_t *flags,unsigned m)
{
    for (unsigned x=0;x<m;++x) flags[x*x%m]=1;
}

static void fill_tables(void)
{
    squares(tables.qr63,63);
    squares(tables.qr65,65);
    squares(tables.qr256,256);
    uint8_t qr[WHEEL]={0};
    squares(qr,WHEEL);
    for (unsigned d=0;d<WHEEL;d+=4) {
        unsigned gap=0;
        for (unsigned i=2*WHEEL;i--;) {
            unsigned t=i%WHEEL;
            gap=qr[(t*t+WHEEL-d)%WHEEL] ? 0 : gap+1;
            if (i<WHEEL) {
                if (gap>UINT8_MAX) abort();
                tables.wheel[d/4][t]=(uint8_t)gap;
            }
        }
    }
    for (unsigned q=0;q<64;++q) {
        Plan *plan=&tables.raw[q];
        plan->stride=1;
        for (unsigned t=0;t<256;++t)
            if (tables.qr256[(t*t-4*q)&255])
                plan->bits[t/64]|=UINT64_C(1)<<(t%64);
    }
    for (unsigned q=0;q<PLAN_COUNT;++q) {
        Plan *p=&tables.plans[q];
        unsigned step=768,first=768;
        for (unsigned a=0;a<768;++a) {
            if (!tables.qr256[(a*a-4*q)&255] || (q%3==2 && a%3)) continue;
            if (first==768) first=a;
            step=gcd_small(step,a-first);
        }
        if (!step || step>24 || first==768) abort();
        p->stride=step;
        p->origin=first%step;
        for (unsigned t=0;t<256;++t) {
            unsigned a=p->origin+t*step;
            if (tables.qr256[(a*a-4*q)&255]) p->bits[t/64]|=UINT64_C(1)<<(t%64);
        }
    }
    unsigned base=0;
    for (unsigned j=0;j<PRIME_COUNT;++j) {
        unsigned p=primes[j];
        uint8_t sq[PMAX]={0};
        squares(sq,p);
        tables.bases[j]=base;
        for (unsigned s=1;s<=24;++s)
            for (unsigned u=1;u<p;++u)
                if (s*u%p==1) { tables.inverse[j][s]=(uint8_t)u; break; }
        for (unsigned d=0;d<p;++d) {
            for (unsigned start=0;start<p;++start) {
                uint64_t word=0;
                for (unsigned bit=0;bit<64;++bit) {
                    unsigned a=start+bit;
                    if (sq[(a*a+p-d)%p]) word|=UINT64_C(1)<<bit;
                }
                tables.phase[base+d*p+start]=word;
            }
        }
        base+=p*p;
    }
    if (base!=PHASE_COUNT) abort();
}

size_t hyper_init(void)
{
    if (atomic_load_explicit(&ready,memory_order_acquire)!=2) {
        unsigned expected=0;
        if (atomic_compare_exchange_strong(&ready,&expected,1)) {
            fill_tables();
            atomic_store_explicit(&ready,2,memory_order_release);
        } else while (atomic_load_explicit(&ready,memory_order_acquire)!=2) {}
    }
    return sizeof(tables)+sizeof(primes)+sizeof(ready);
}

static uint64_t floor_root(HyperWord x)
{
    uint64_t r=(uint64_t)sqrt((double)x);
    while ((HyperWord)r*r>x) --r;
    while ((HyperWord)(r+1)*(r+1)<=x) ++r;
    return r;
}

static uint64_t proper(HyperWord n,uint64_t v)
{
    if (!v) return 0;
    uint64_t r=(uint64_t)(n%v);
    while (r) { uint64_t next=v%r; v=r; r=next; }
    return v>1 && v<n ? v : 0;
}

typedef struct {
    HyperWord n,d;
    uint64_t start;
    uint32_t terms;
    HyperStats s;
} Search;

static uint64_t inspect(Search *s,uint64_t a)
{
    ++s->s.survivors;
    HyperWord v=(HyperWord)a*a-s->d;
    if (!tables.qr256[(uint8_t)v] || !tables.qr63[(unsigned)(v%63)]
        || !tables.qr65[(unsigned)(v%65)]) return 0;
    ++s->s.roots;
    /* sqrt(v)<2^48 for the complete public input range. A true square's
       root rounds to the same integer under ordinary binary64 arithmetic. */
    uint64_t b=(uint64_t)(sqrt((double)v)+0.5);
    if ((HyperWord)b*b!=v) return 0;
    uint64_t factor=proper(s->n,a-b);
    if (!factor) factor=proper(s->n,a+b);
    if (factor) {
        s->s.split_offset=(uint32_t)(a-s->start);
        s->s.span=(uint64_t)s->s.split_offset+1;
    }
    return factor;
}

static uint64_t first_admissible(uint64_t start,const Plan *p)
{
    unsigned rem=(unsigned)(start%p->stride);
    unsigned shift=p->origin>=rem ? p->origin-rem : p->origin+p->stride-rem;
    return start+shift;
}

static uint64_t scalar(Search *s,const Plan *p)
{
    uint64_t stop=s->start+s->terms;
    for (uint64_t a=first_admissible(s->start,p);a<stop;a+=p->stride) {
        uint64_t factor=inspect(s,a);
        if (factor) return factor;
    }
    return 0;
}

static uint64_t wheel(Search *s)
{
    const uint8_t *next=tables.wheel[(unsigned)((s->d/4)%(WHEEL/4))];
    unsigned pos=(unsigned)(s->start%WHEEL),skip=next[pos];
    uint64_t a=s->start+skip,stop=s->start+s->terms;
    pos+=skip;
    if (pos>=WHEEL) pos-=WHEEL;
    while (a<stop) {
        uint64_t factor=inspect(s,a);
        if (factor) return factor;
        if (++pos==WHEEL) pos=0;
        skip=next[pos];
        a+=1+skip;
        pos+=skip;
        if (pos>=WHEEL) pos-=WHEEL;
    }
    return 0;
}

typedef struct { const uint64_t *word; unsigned p,h,delta; } Phase;

static uint64_t packed(Search *s,const Plan *plan)
{
    unsigned stride=plan->stride;
    uint64_t a=first_admissible(s->start,plan), stop=s->start+s->terms;
    if (a>=stop) return 0;
    uint64_t count=(stop-1-a)/stride+1;
    unsigned t=(unsigned)((a-plan->origin)/stride)&255;
    unsigned shift=t%64, block=t/64;
    uint64_t dyadic[4];
    for (unsigned j=0;j<4;++j) {
        dyadic[j]=plan->bits[j]>>shift;
        if (shift) dyadic[j]|=plan->bits[(j+1)&3]<<(64-shift);
    }
    Phase phases[PRIME_COUNT];
    unsigned used=0;
    for (unsigned j=0;j<PRIME_COUNT;++j) {
        unsigned p=primes[j],inv=tables.inverse[j][stride];
        /* The compressed progression is identically zero modulo 3 when
           3 divides stride; the corresponding necessary condition is met. */
        if (!inv) continue;
        unsigned d=(unsigned)(s->d%p)*inv*inv%p;
        if (!d) continue; /* a²−D is a square for every a mod p */
        phases[used++]=(Phase){tables.phase+tables.bases[j]+d*p,p,
                               (unsigned)(a%p)*inv%p,64%p};
    }
    while (count) {
        ++s->s.blocks;
        uint64_t mask=dyadic[block];
        block=(block+1)&3;
        for (unsigned j=0;j<used;++j) {
            Phase *p=&phases[j];
            mask&=p->word[p->h];
            p->h+=p->delta;
            if (p->h>=p->p) p->h-=p->p;
        }
        if (count<64) mask&=(UINT64_C(1)<<count)-1;
        while (mask) {
            unsigned i=(unsigned)__builtin_ctzll(mask);
            uint64_t factor=inspect(s,a+(uint64_t)stride*i);
            if (factor) return factor;
            mask&=mask-1;
        }
        if (count<=64) break;
        count-=64;
        a+=64u*stride;
    }
    return 0;
}

HyperWord hyper_split(HyperWord n,unsigned k,uint32_t terms,unsigned method,HyperStats *stats)
{
    if (n<=1 || !(n&1) || n>>104 || !k || k>65535 || method>HYPER_STRIDE_MASK) abort();
    (void)hyper_init();
    Search s={.n=n,.d=4*(HyperWord)k*n,.terms=terms};
    s.s.split_offset=UINT32_MAX;
    uint64_t factor=0;
    if (!terms) goto done;
    if (k>1 && (factor=proper(n,k))) goto done;
    s.start=floor_root(s.d);
    if ((HyperWord)s.start*s.start<s.d) ++s.start;
    const Plan *plan=&tables.plans[(unsigned)((s.d/4)%PLAN_COUNT)];
    s.s.span=terms;
    switch (method) {
        case HYPER_SCALAR: factor=scalar(&s,plan); break;
        case HYPER_WHEEL: factor=wheel(&s); break;
        case HYPER_MASK: factor=packed(&s,&tables.raw[(unsigned)(s.d/4)&63]); break;
        case HYPER_STRIDE_MASK: factor=packed(&s,plan); break;
    }
done:
    if (stats) *stats=s.s;
    return factor;
}
