#ifndef ASAL_PAIRED_H
#define ASAL_PAIRED_H
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#ifdef PAIR_REFINED
#include "paired_fast.h"
extern unsigned pair_cap, pair_bits, pair_recip;
#endif

enum { PAIR_DISABLED, PAIR_16, PAIR_64, PAIR_SHIFT, PAIR_ALL, PAIR_UNIFORM };
typedef struct {
    uint32_t q, root, inverse;
    uint64_t a;
#ifdef PAIR_REFINED
    uint64_t multiplier;
    uint32_t offset;
#endif
} PairRoot;
typedef struct {
    PairRoot roots[64];
    unsigned count, largest;
} PairCache;
typedef struct {
    uint64_t polys, visits, promoted, candidates, full, pairs, promoted_pairs, native_lost;
} PairStats;

extern unsigned pair_mode, pair_counting;
extern PairStats pair_stats;
/* The following two buffers are used only during the separate audit pass. */
extern uint8_t pair_mask[8192];
extern unsigned pair_original;
#ifdef PAIR_COUNTER_FREE
#define pair_counting 0
#endif

static inline unsigned pair_capacity(void)
{
#ifdef PAIR_REFINED
    return pair_cap;
#else
    return pair_mode==PAIR_16 ? 16 : 64;
#endif
}

static inline unsigned pair_targeted(void)
{
    return pair_mode >= PAIR_16 && pair_mode <= PAIR_ALL;
}

/* Return 0 when the coefficient is not invertible modulo the residual. */
static inline uint32_t pair_inverse(uint32_t a, uint32_t q)
{
    int64_t x=0, y=1;
    uint32_t r=q, s=a;
    while (s) {
        uint32_t d=r/s, next_r=r-d*s;
        int64_t next_x=x-(int64_t)d*y;
        x=y; y=next_x; r=s; s=next_r;
    }
    return r==1 ? (uint32_t)(x<0 ? x+q : x) : 0;
}

static inline unsigned pair_accepts(const PairCache *cache,unsigned q)
{
    unsigned cap=pair_capacity();
    return cache->count<cap || q<cache->roots[cache->largest].q;
}

/* The native hash only offers new keys. Delay the wide modulus until admission. */
static inline void pair_store(PairCache *cache, uint32_t q, uint32_t root)
{
    unsigned cap=pair_capacity();
    unsigned idx=cache->count<cap ? cache->count++ : cache->largest;
    cache->roots[idx]=(PairRoot){.q=q,.root=root};
#ifdef PAIR_REFINED
    if (pair_recip) cache->roots[idx].multiplier=UINT64_MAX/q;
#endif
    if (cache->count==cap) {
        cache->largest=0;
        for (unsigned j=1;j<cap;++j)
            if (cache->roots[j].q>cache->roots[cache->largest].q) cache->largest=j;
    }
}

static inline void pair_promote(uint8_t *sv,unsigned i,unsigned floor)
{
    if (sv[i]>=128 || sv[i]<floor) return;
    sv[i]|=128;
    if (pair_counting) {
        pair_mask[i>>3]|=(uint8_t)(1u<<(i&7));
        ++pair_stats.promoted;
    }
}

static inline void pair_mark(PairCache *cache,uint8_t *sv,unsigned length,uint64_t a,
                             int64_t b,unsigned disp,unsigned log2_weight)
{
    if (pair_counting) {
        if (length>sizeof(pair_mask)*8 || !a) abort();
        ++pair_stats.polys;
        memset(pair_mask,0,(length+7)/8);
        pair_original=0;
        for (unsigned i=0;i<length;++i) pair_original+=sv[i]>>7;
    }
    unsigned credit=4*log2_weight;
#ifdef PAIR_REFINED
    credit=pair_bits*log2_weight;
#endif
    unsigned floor=(pair_mode==PAIR_ALL || credit>=128) ? 0 : 128-credit;
    if (pair_mode==PAIR_UNIFORM) {
        for (unsigned i=0;i<length;++i) pair_promote(sv,i,floor);
        if (pair_counting) pair_stats.visits+=length;
        return;
    }
    for (unsigned j=0;j<cache->count;++j) {
        PairRoot *p=&cache->roots[j];
        uint32_t q=p->q;
        if (p->a!=a) {
            p->a=a;
#ifdef PAIR_REFINED
            if (pair_recip) {
                p->inverse=pair_inverse(pair_mod(a,p->multiplier,q),q);
                p->offset=pair_mod((uint64_t)p->root*p->inverse,p->multiplier,q);
            } else
#endif
            p->inverse=pair_inverse((uint32_t)(a%q),q);
        }
        if (!p->inverse) continue;
#ifdef PAIR_REFINED
        if (pair_recip) {
            unsigned rb=pair_signed_mod(b,p->multiplier,q);
            unsigned base=disp+(pair_mode==PAIR_SHIFT ? q/2 : 0);
            unsigned centre=pair_mod((uint64_t)(q-rb)*p->inverse+base,p->multiplier,q);
            unsigned x=centre+p->offset;
            unsigned starts[2];
            starts[0]=x>=q ? x-q : x;
            starts[1]=centre<p->offset ? q+centre-p->offset : centre-p->offset;
            unsigned nroots=starts[0]==starts[1] ? 1 : 2;
            for (unsigned h=0;h<nroots;++h)
                for (unsigned i=starts[h];i<length;i+=q) {
                    if (pair_counting) ++pair_stats.visits;
                    pair_promote(sv,i,floor);
                }
            continue;
        }
#endif
        int64_t rem=b%(int64_t)q;
        unsigned bmod=(unsigned)(rem<0 ? rem+q : rem);
        unsigned base=disp+(pair_mode==PAIR_SHIFT ? q/2 : 0);
        unsigned roots[2]={p->root,p->root ? q-p->root : 0};
        unsigned nroots=roots[0]==roots[1] ? 1 : 2;
        for (unsigned h=0;h<nroots;++h) {
            unsigned idx=(unsigned)(((uint64_t)(q+roots[h]-bmod)*p->inverse+base)%q);
            for (unsigned i=idx;i<length;i+=q) {
                if (pair_counting) ++pair_stats.visits;
                pair_promote(sv,i,floor);
            }
        }
    }
}

static inline unsigned pair_added(unsigned i) { return (pair_mask[i>>3]>>(i&7))&1; }
#endif
