#ifndef ASAL_STRIDE_H
#define ASAL_STRIDE_H
#include <stdint.h>
#include <string.h>
#include <stdlib.h>

enum { STRIDE_OFF, STRIDE_DENSE, STRIDE_COMPRESSED, STRIDE_INPLACE };
typedef struct {
    uint64_t attempts, polys, selected, painted, candidates, digest;
} StrideStats;
extern unsigned stride_mode, stride_level, stride_complement;
extern unsigned stride_every;
extern StrideStats stride_stats;

/* p is odd, so p^-1 mod 16 = p^3 mod 16. */
static inline unsigned stride_root(unsigned u,unsigned p,unsigned r,unsigned shift)
{
    unsigned mask=(1u<<shift)-1;
    unsigned inverse=p*p*p;
    unsigned i=u+p*((r-u)*inverse&mask);
    return (i-r)>>shift;
}

typedef struct { unsigned shift,count,r[2]; } StrideLanes;

static inline StrideLanes stride_classes(uint32_t a,uint32_t b2,uint32_t c,uint32_t disp,
                                         unsigned level,unsigned complement)
{
    StrideLanes s={.shift=level==3 ? 1 : level-1};
    unsigned step=1u<<s.shift,mask=(1u<<level)-1;
    for (unsigned r=0;r<step;++r) {
        uint32_t x=r-disp;
        uint32_t q=(a*x+b2)*x+c;
        if (((q&mask)==0)==complement) continue;
        if (s.count==2) abort();
        s.r[s.count++]=r;
    }
    if (s.count!=(level==3 ? 1u : 2u)) abort();
    return s;
}

static inline void stride_fill(uint8_t *dst,unsigned len,const uint16_t *sinit,
                               const uint8_t *pattern,unsigned period,unsigned weight,
                               unsigned r,unsigned shift)
{
    uint8_t compact[16*128+8];
    unsigned step=1u<<shift,repeat=period>>shift;
    if (!repeat || repeat>16*128) abort();
    for (unsigned i=0;i<repeat;++i) compact[i]=pattern[r+(i<<shift)];
    while (repeat<8) { memcpy(compact+repeat,compact,repeat); repeat*=2; }
    memcpy(compact+repeat,compact,8);
    unsigned off=0,t=0;
    for (unsigned j=0;sinit[2*j]!=len;++j) {
        unsigned end=sinit[2*j+2]>>shift;
        unsigned add=sinit[2*j+1]*weight;
        uint64_t mask=UINT64_C(0x0101010101010101)*add;
        for (;t+8<=end;t+=8) {
            uint64_t word;
            memcpy(&word,compact+off,8);
            word+=mask;
            memcpy(dst+t,&word,8);
            off+=8;
            if (off>=repeat) off-=repeat;
        }
        for (;t<end;++t) {
            dst[t]=(uint8_t)(compact[off]+add);
            if (++off==repeat) off=0;
        }
    }
    if (t!=len/step) abort();
}

static inline void stride_emit(uint8_t *sv,const uint8_t *buf,unsigned count,unsigned r,unsigned shift)
{
    /* The native candidate scanner needs only the high bit. */
    for (unsigned j=0;j<count;j+=8) {
        uint64_t scores;
        memcpy(&scores,buf+j,8);
        uint64_t high=scores&UINT64_C(0x8080808080808080);
        while (high) {
#if defined(__BYTE_ORDER__) && __BYTE_ORDER__ == __ORDER_BIG_ENDIAN__
            unsigned index=7-(unsigned)__builtin_ctzll(high)/8;
#else
            unsigned index=(unsigned)__builtin_ctzll(high)/8;
#endif
            sv[r+((j+index)<<shift)]=128;
            high&=high-1;
        }
    }
}
#endif
