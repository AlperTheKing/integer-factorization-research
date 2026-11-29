#ifndef ASAL_WINDOW_GEOMETRY_H
#define ASAL_WINDOW_GEOMETRY_H
#include <math.h>
#include <stdlib.h>
#include "native_api.h"

typedef struct { unsigned start, length; } WinInterval;

static inline unsigned win_start(double centre,unsigned selected,unsigned blocks)
{
    double left=centre/64.-0.5*selected;
    if (left<=0.) return 0;
    if (left>=blocks-selected) return blocks-selected;
    return (unsigned)(left+0.5);
}

static inline unsigned win_intervals(unsigned mode,unsigned divisor,unsigned ordinal,unsigned length,
                                     unsigned disp,double a,double b,double sqrt_kn,WinInterval result[2])
{
    if ((length&63) || !length || mode>3 || !(divisor==2 || divisor==4 || divisor==8)) abort();
    unsigned blocks=length/64, used=blocks/divisor;
    if (!used) used=1;
    if (mode==1) {
        result[0]=(WinInterval){64*((blocks-used)/2),64*used};
        return 1;
    }
    if (mode==2 || used==1) {
        double root=disp+((ordinal&1 ? -sqrt_kn : sqrt_kn)-b)/a;
        result[0]=(WinInterval){64*win_start(root,used,blocks),64*used};
        return 1;
    }
    unsigned nleft=used/2,nright=used-nleft;
    unsigned left=win_start(disp+(-sqrt_kn-b)/a,nleft,blocks);
    unsigned right=win_start(disp+(sqrt_kn-b)/a,nright,blocks);
    if (left+nleft>right) {
        result[0]=(WinInterval){64*win_start(disp-b/a,used,blocks),64*used};
        return 1;
    }
    result[0]=(WinInterval){64*left,64*nleft};
    result[1]=(WinInterval){64*right,64*nright};
    return 2;
}

/* inv=floor((2^32-1)/p) is already present in the evaluator. */
static inline unsigned win_mod(unsigned x,unsigned p,uint32_t inv)
{
    unsigned q=(uint32_t)(((uint64_t)x*inv)>>32);
    unsigned rem=x-q*p;
    return rem>=p ? rem-p : rem;
}

static inline uint16_t win_shift(unsigned root,unsigned delta,unsigned p)
{
    return (uint16_t)(root<delta ? root+p-delta : root-delta);
}

static inline void win_clip_scores(const uint16_t *full,uint16_t *short_tab,unsigned off,unsigned len)
{
    unsigned j=0,out=0;
    while (full[2*j+2]<=off) ++j;
    short_tab[0]=0;
    for (;;) {
        short_tab[2*out+1]=full[2*j+1];
        unsigned end=full[2*j+2];
        if (end>=off+len) break;
        short_tab[2*++out]=(uint16_t)(end-off);
        ++j;
    }
    short_tab[2*out+2]=(uint16_t)len;
}
#endif
