#ifndef COLLISION104_MONT_H
#define COLLISION104_MONT_H
#include "stage.h"

typedef CollisionWord CWord;
typedef struct { CWord n,one; uint64_t ni; } Mod;

static inline Mod modulus(CWord n)
{
    uint64_t inv=1;
    for (unsigned i=0;i<6;++i) inv*=2-(uint64_t)n*inv;
    return (Mod){n,(-n)%n,-inv};
}

/* Two 64-bit Montgomery limbs, as in ../hyper104/bsgs.c. */
static inline CWord multiply(const Mod *m,CWord x,CWord y)
{
    CWord t=0;
    for (unsigned i=0;i<2;++i) {
        uint64_t limb=(uint64_t)y;
        CWord lo=(CWord)(uint64_t)x*limb+(uint64_t)t;
        CWord hi=(x>>64)*limb+(lo>>64)+(t>>64);
        uint64_t f=(uint64_t)lo*m->ni;
        CWord carry=((CWord)f*(uint64_t)m->n+(uint64_t)lo)>>64;
        t=hi+(CWord)f*(m->n>>64)+carry;
        y>>=64;
    }
    return t>=m->n ? t-m->n : t;
}

static inline CWord twice(const Mod *m,CWord x)
{
    x+=x;
    return x>=m->n ? x-m->n : x;
}

static inline CWord difference(const Mod *m,CWord x,CWord y)
{
    return x>=y ? x-y : x+(m->n-y);
}

static inline CWord power_two(const Mod *m,CWord e,int inverse)
{
    if (!e) return m->one;
    uint64_t hi=(uint64_t)(e>>64);
    int bit=hi ? 127-__builtin_clzll(hi) : 63-__builtin_clzll((uint64_t)e);
    CWord x=m->one;
    for (;bit>=0;--bit) {
        x=multiply(m,x,x);
        if ((e>>bit)&1)
            x=inverse ? (x+((x&1) ? m->n : 0))>>1 : twice(m,x);
    }
    return x;
}

static inline CWord gcd_word(CWord x,CWord odd)
{
    if (!x) return odd;
    for (;;) {
        uint64_t low=(uint64_t)x;
        unsigned t=low ? (unsigned)__builtin_ctzll(low) : 64u+(unsigned)__builtin_ctzll((uint64_t)(x>>64));
        x>>=t;
        if (x==odd) return x;
        if (x>odd) x-=odd;
        else { CWord d=odd-x; odd=x; x=d; }
    }
}

#endif
