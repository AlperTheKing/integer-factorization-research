#include "bsgs.h"

#include <math.h>
#include <stdlib.h>

typedef BsgsWord Word;
enum { W = 1440, MASK_WORDS = (W+63)/64 };
static uint64_t sums[W][MASK_WORDS];
static uint16_t counts[W];
static int initialized;

size_t bsgs_init(void)
{
    if (!initialized) {
        /* All ordered odd residues are admissible factors. Include nonunits
           so the filter remains valid even if N shares a prime with W. */
        for (unsigned x=1;x<W;x+=2)
            for (unsigned y=x;y<W;y+=2) {
                unsigned n=x*y%W, a=(x+y)%W;
                sums[n][a/64] |= UINT64_C(1)<<(a%64);
            }
        for (unsigned n=1;n<W;n+=2)
            for (unsigned i=0;i<MASK_WORDS;++i)
                counts[n] += (uint16_t)__builtin_popcountll(sums[n][i]);
        initialized=1;
    }
    return sizeof(sums)+sizeof(counts);
}

typedef struct { Word n; uint64_t neg_inv; } Mod;

/* Two radix-2^64 reductions as in cfrac104/stage.c. */
static inline Word mul(const Mod *m, Word x, Word y)
{
    Word t=0;
    uint64_t nl=(uint64_t)m->n, nh=(uint64_t)(m->n>>64);
    for (unsigned i=0;i<2;++i) {
        uint64_t limb=(uint64_t)y;
        Word low=(Word)(uint64_t)x*limb+(uint64_t)t;
        Word high=(x>>64)*limb+(low>>64)+(t>>64);
        uint64_t f=(uint64_t)low*m->neg_inv;
        Word carry=((Word)f*nl+(uint64_t)low)>>64;
        t=high+(Word)f*nh+carry;
        y>>=64;
    }
    return t>=m->n ? t-m->n : t;
}

static inline Word half(Word x, Word n)
{
    return (x+((x&1) ? n : 0))>>1;
}

static Word power_two(const Mod *m, Word one, Word e, int inverse)
{
    Word x=one;
    if (!e) return one;
    uint64_t top=(uint64_t)(e>>64);
    int high=top ? 127-__builtin_clzll(top) : 63-__builtin_clzll((uint64_t)e);
    for (int i=high;i>=0;--i) {
        x=mul(m,x,x);
        if ((e>>i)&1) {
            if (inverse) x=half(x,m->n);
            else { x+=x; if (x>=m->n) x-=m->n; }
        }
    }
    return x;
}

/* Divide a Montgomery residue by 2^gap. The 24-bit chunk keeps the
   unreduced numerator below 2^128 for all N<2^104. */
static inline Word divide_gap(const Mod *m, Word x, unsigned gap)
{
    while (gap) {
        unsigned g=gap>24 ? 24 : gap;
        uint64_t f=((uint64_t)x*m->neg_inv)&((UINT64_C(1)<<g)-1);
        x=(x+(Word)f*m->n)>>g;
        gap-=g;
    }
    return x;
}

static uint64_t root(Word x)
{
    uint64_t t=(uint64_t)sqrt((double)x);
    while ((Word)t*t>x) --t;
    while ((Word)(t+1)*(t+1)<=x) ++t;
    return t;
}

/* The exact square and product check eliminates aliases modulo ord_N(2). */
static Word verify(Word n, uint64_t a)
{
    Word disc=(Word)a*a-4*n;
    uint64_t b=root(disc);
    if ((Word)b*b!=disc || ((a^b)&1)) return 0;
    uint64_t p=(a-b)/2;
    return p>1 && (Word)p*(a-p)==n ? p : 0;
}

typedef struct { uint64_t lo,hi; unsigned off,next; } Entry;
typedef struct { unsigned *head,mask,used; Entry *entry; } Table;
static inline unsigned bucket(Word x, unsigned mask)
{
    uint64_t h=(uint64_t)x^((uint64_t)(x>>64)*UINT64_C(0x9e3779b97f4a7c15));
    h ^= h>>33;
    h *= UINT64_C(0xff51afd7ed558ccd);
    return (unsigned)(h^(h>>32))&mask;
}

static inline void insert(Table *t, Word x, unsigned offset)
{
    unsigned key=bucket(x,t->mask), index=t->used++;
    t->entry[index]=(Entry){(uint64_t)x,(uint64_t)(x>>64),offset,t->head[key]};
    t->head[key]=index+1;
}

/* The sorted absolute sum residues become sorted offsets after cyclic
   rotation by the interval start. This list is periodic in the giant stride. */
static unsigned offsets(unsigned nm, unsigned start, uint16_t out[W])
{
    unsigned count=0;
    for (unsigned pass=0;pass<2;++pass) {
        unsigned lo=pass ? 0 : start, hi=pass ? start : W;
        if (hi==lo) continue;
        for (unsigned i=lo/64;i<=(hi-1)/64;++i) {
            uint64_t x=sums[nm][i];
            if (i==lo/64) x&=UINT64_MAX<<(lo%64);
            if (i==(hi-1)/64 && hi%64) x&=(UINT64_C(1)<<(hi%64))-1;
            while (x) {
                unsigned a=64*i+(unsigned)__builtin_ctzll(x);
                out[count++]=(uint16_t)(a+W*pass-start);
                x&=x-1;
            }
        }
    }
    return count;
}

Word bsgs_split(Word n, unsigned terms, int wheel, BsgsStats *stats)
{
    BsgsStats s={.offset=UINT32_MAX};
    if (n<=1 || (n>>104) || !(n&1) || terms>(1u<<28)) abort();
    if (!terms) { if (stats) *stats=s; return 0; }
    uint64_t start=1+root(4*n-1);
    unsigned max_babies,stride,period_count=0;
    uint16_t off[W];
    if (wheel) {
        bsgs_init();
        unsigned nm=(unsigned)(n%W);
        period_count=offsets(nm,(unsigned)(start%W),off);
        if (!period_count || period_count!=counts[nm]) abort();
        unsigned periods=(unsigned)(sqrt((double)terms/(W*period_count))+.5);
        if (!periods) periods=1;
        stride=W*periods;
        max_babies=period_count*periods;
    } else {
        stride=(unsigned)sqrt((double)terms);
        if (stride*stride<terms) ++stride;
        max_babies=stride;
    }
    s.stride=stride;
    unsigned buckets=1;
    while (buckets<2*max_babies) buckets*=2;
    Table table={.head=calloc(buckets,sizeof(unsigned)),.mask=buckets-1,
                 .entry=malloc(max_babies*sizeof(Entry))};
    if (!table.head || !table.entry) abort();
    uint64_t inv=1;
    for (unsigned i=0;i<6;++i) inv*=2-(uint64_t)n*inv;
    Mod m={n,-inv};
    Word one=(-(Word)n)%n;  /* 2^128 mod n */
    Word baby=one;
    unsigned baby_range=terms<stride ? terms : stride;
    if (wheel) {
        unsigned old=0;
        for (unsigned base=0;base<baby_range;base+=W) {
            for (unsigned t=0;t<period_count;++t) {
                unsigned j=base+off[t];
                if (j>=baby_range) break;
                baby=divide_gap(&m,baby,j-old);
                insert(&table,baby,j);
                old=j;
            }
        }
    } else {
        for (unsigned j=0;j<baby_range;++j) {
            insert(&table,baby,j);
            baby=half(baby,n);
        }
    }
    s.babies=table.used;
    Word giant=power_two(&m,one,n+1-start,1);
    Word step=power_two(&m,one,stride,0),factor=0;
    for (unsigned base=0;base<terms;base+=stride) {
        ++s.giants;
        for (unsigned link=table.head[bucket(giant,table.mask)];link;) {
            const Entry e=table.entry[link-1];
            link=e.next;
            if (e.lo!=(uint64_t)giant || e.hi!=(uint64_t)(giant>>64)) continue;
            ++s.collisions;
            unsigned j=base+e.off;
            if (j>=terms) continue;
            ++s.square_tests;
            factor=verify(n,start+j);
            if (factor) {s.offset=j; break;}
        }
        if (factor) break;
        giant=mul(&m,giant,step);
    }
    free(table.head); free(table.entry);
    if (stats) *stats=s;
    return factor;
}
