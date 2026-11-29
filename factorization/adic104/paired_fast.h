#ifndef ASAL_PAIRED_FAST_H
#define ASAL_PAIRED_FAST_H
/* q < 2^20; m=floor((2^64-1)/q) is exact or low by one reciprocal unit.
   For x<2^64 its quotient estimate is low by at most one integer. */
static inline uint32_t pair_mod(uint64_t x,uint64_t m,uint32_t q)
{
    uint64_t quotient=(uint64_t)(((__uint128_t)x*m)>>64);
    uint64_t r=x-quotient*q;
    return (uint32_t)(r>=q ? r-q : r);
}

static inline uint32_t pair_signed_mod(int64_t b,uint64_t m,uint32_t q)
{
    if (b>=0) return pair_mod((uint64_t)b,m,q);
    uint32_t r=pair_mod(0-(uint64_t)b,m,q);
    return r ? q-r : 0;
}
#endif
