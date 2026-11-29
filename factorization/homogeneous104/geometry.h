#ifndef ASAL_HOMOGENEOUS104_GEOMETRY_H
#define ASAL_HOMOGENEOUS104_GEOMETRY_H
#include <stdint.h>

typedef struct { int64_t lo; unsigned len; } hm_band;

static inline uint64_t hm_isqrt128(__uint128_t x)
{
    if (!x) return 0;
    uint64_t hi=x>>64, lo=x;
    unsigned bits=hi ? 128u-__builtin_clzll(hi) : 64u-__builtin_clzll(lo);
    __uint128_t r=(__uint128_t)1<<((bits+1)/2);
    for (;;) {
        __uint128_t next=(r+x/r)/2;
        if (next>=r) return (uint64_t)r;
        r=next;
    }
}

static inline int64_t hm_floor_div(__int128 x, int64_t a)
{
    return (int64_t)(x/a-(x%a<0));
}

static inline unsigned hm_bands(int64_t a, int64_t b, uint64_t h, unsigned length,
                                unsigned disp, unsigned v, hm_band out[2])
{
    if (v==1) {
        out[0]=(hm_band){-(int64_t)disp,length};
        return 1;
    }
    unsigned w=length/(2*v);
    if (!w) w=1;
    int64_t lo=hm_floor_div((__int128)v*(-(__int128)h-b),a)-(int64_t)(w/2);
    int64_t hi=hm_floor_div((__int128)v*((__int128)h-b),a)-(int64_t)(w/2);
    out[0]=(hm_band){lo,w};
    if (hi<=lo+(int64_t)w) {
        out[0].len=(unsigned)(hi-lo)+w;
        return 1;
    }
    out[1]=(hm_band){hi,w};
    return 2;
}

static inline unsigned hm_primitive(int64_t u, unsigned v)
{
    int64_t rem=u%(int64_t)v;
    unsigned a=v, b=(unsigned)(rem<0 ? -rem : rem);
    while (b) {
        unsigned c=a%b;
        a=b;
        b=c;
    }
    return a==1;
}
#endif
