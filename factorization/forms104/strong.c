/* Single-generator class-group trial with a fixed odd-order continuation. */
#include "strong.h"
#include "wordform.h"
#include <stdlib.h>

/* Odd part of lcm(1,...,bound), least-significant limb first. */
static const uint64_t e32[]={UINT64_C(4512611027925)};
static const uint64_t e128[] = {
    UINT64_C(0xc389ac3ac28f164f), UINT64_C(0x21f8b4f8bf49fe20), UINT64_C(0x116d6e563d21a)
};
static const uint64_t e512[] = {
    UINT64_C(0x11ce8473c1ea330b), UINT64_C(0xda912dcdffcf7976),
    UINT64_C(0x902ab6d82dd94e50), UINT64_C(0x54854959ce96fd66),
    UINT64_C(0x1e4225452cf3f148), UINT64_C(0x8727782c3ae55af8),
    UINT64_C(0xb128bad2bf9e1864), UINT64_C(0x9383ccf2a0623e8d),
    UINT64_C(0x66f66995ed5c02e2), UINT64_C(0xef0af7b2a1a62e97),
    UINT64_C(0xf780ebd253e980c7), UINT64_C(0x33dfe815)
};

static void square(WfForm *x, FsStats *s)
{
    wordform_square(x,x);
    ++s->squares; ++s->reductions;
}

static WfForm product(const WfForm *x, const WfForm *y, FsStats *s)
{
    WfForm z;
    wordform_compose(&z,x,y);
    ++s->compositions; ++s->reductions;
    return z;
}

static unsigned bit(const uint64_t *n, int i)
{
    return (unsigned)((n[i/64]>>(i%64))&1);
}

WfForm fs_word_odd_lcm(WfForm g, unsigned bound, FsStats *s)
{
    if (bound!=32 && bound!=128 && bound!=512) abort();
    const uint64_t *words=bound==512 ? e512 : bound==128 ? e128 : e32;
    int hi=bound==512 ? 733 : bound==128 ? 176 : 42;
    WfForm twice=g,odd[8],r=g;
    square(&twice,s);
    odd[0]=g;
    for (unsigned i=1; i<8; ++i) odd[i]=product(odd+i-1,&twice,s);
    int first=1;
    while (hi>=0) {
        if (!bit(words,hi)) {
            square(&r,s);
            --hi;
            continue;
        }
        int lo=hi>3 ? hi-3 : 0;
        while (!bit(words,lo)) ++lo;
        unsigned digit=0;
        for (int j=hi;j>=lo;--j) digit=2*digit+bit(words,j);
        if (first) {
            r=odd[digit/2];
            first=0;
        } else {
            for (int j=hi;j>=lo;--j) square(&r,s);
            r=product(&r,odd+digit/2,s);
        }
        hi=lo-1;
    }
    return r;
}

static unsigned self_inverse(const WfForm *x)
{
    return !x->b || x->a==x->c || (int64_t)x->a==x->b;
}

static int sweep(FsWord n, WfForm *x, FsWord *d, FsStats *s)
{
    for (unsigned i=0;;++i) {
        ++s->checkpoints;
        if (x->a==1) { ++s->principals; return 1; }
        if (self_inverse(x)) {
            ++s->ambiguities;
            *d=fs_ambiguous_divisor(n,x->a,x->b,x->c);
            return 1;
        }
        if (i==64) return 0;
        square(x,s);
    }
}

typedef struct { uint64_t a; int64_t b; } Key;

static unsigned bucket(uint64_t a, int64_t b)
{
    uint64_t mag=(uint64_t)(b<0 ? -b : b);
    uint64_t v=a*UINT64_C(0x9e3779b97f4a7c15)+mag*UINT64_C(0xc2b2ae3d27d4eb4f);
    return (unsigned)(v>>56);
}

/* R has odd order. Use inversion symmetry and search only odd exponents.
   For each center 255+510j the even offsets 0..254 on either side
   cover a contiguous block of 255 odd integers. */
static unsigned odd_multiple(WfForm r, unsigned parity, FsStats *s)
{
    uint8_t slots[256]={0};
    Key baby[128];
    WfForm step=r;
    square(&step,s);
    WfForm walk={.a=1,.b=(int64_t)parity,.c=0};
    for (unsigned i=0;i<128;++i) {
        if (i==1) walk=step;
        else if (i>1) walk=product(&walk,&step,s);
        if (i && walk.a==1) return i>>__builtin_ctz(i);
        unsigned b=bucket(walk.a,walk.b);
        while (slots[b]) b=(b+1)&255;
        slots[b]=(uint8_t)(i+1);
        baby[i]=(Key){walk.a,walk.b};
    }
    WfForm giant=product(&walk,&r,s); /* R^255 */
    step=giant;
    square(&step,s);                 /* R^510 */
    for (unsigned center=255;center<=65535+254;center+=510) {
        unsigned b=bucket(giant.a,giant.b);
        while (slots[b]) {
            unsigned i=(unsigned)slots[b]-1;
            if (giant.a==baby[i].a) {
                if (giant.b==baby[i].b && center-2*i<=65536)
                    return center-2*i;
                if ((giant.b==-baby[i].b || (self_inverse(&giant) && giant.b==baby[i].b)) &&
                    center+2*i<=65536) return center+2*i;
            }
            b=(b+1)&255;
        }
        if (center+510>65535+254) break;
        giant=product(&giant,&step,s);
    }
    return 0;
}

FsWord fs_strong(FsWord n, unsigned k, unsigned generator,
                 unsigned bound, unsigned stage2, FsStats *stats)
{
    if ((bound!=128 && bound!=512) || (stage2!=0 && stage2!=65536)) abort();
    FsStats local;
    if (!stats) stats=&local;
    *stats=(FsStats){0};
    fmpz_t D;
    qfb_t seed;
    fmpz_init(D); qfb_init(seed);
    FsWord d=fs_generator(n,k,generator,D,seed,&stats->split_prime);
    if (d) stats->direct=1;
    if (!d && stats->split_prime) {
        ++stats->reductions;
        WfForm g;
        wordform_import(&g,seed);
        WfForm p=fs_word_odd_lcm(g,bound,stats),x=p;
        if (!sweep(n,&x,&d,stats) && stage2) {
            unsigned e=odd_multiple(x,(unsigned)fmpz_is_odd(D),stats);
            if (e) {
                stats->stage2_exponent=e;
                x=p;
                for (int j=30-__builtin_clz(e);j>=0;--j) {
                    square(&x,stats);
                    if ((e>>j)&1) x=product(&x,&p,stats);
                }
                if (!sweep(n,&x,&d,stats)) abort(); /* e annihilates the odd part. */
            }
        }
    }
    qfb_clear(seed); fmpz_clear(D);
    if (d && (d<=1 || d>=n || n%d)) abort();
    return d;
}
