#ifndef ASAL_HYPER104_STAGE_H
#define ASAL_HYPER104_STAGE_H

#include <stddef.h>
#include <stdint.h>

typedef unsigned __int128 HyperWord;

enum { HYPER_SCALAR, HYPER_WHEEL, HYPER_MASK, HYPER_STRIDE_MASK };

typedef struct {
    uint64_t span, survivors, roots, blocks;
    uint32_t split_offset;
} HyperStats;

/* Returns bytes of shared input-independent tables. Initialization is idempotent. */
size_t hyper_init(void);

/* Search ceil(sqrt(4*k*n)) through ceil(sqrt(4*k*n))+terms-1 inclusive.
   n must be odd, 1<n<2^104; 1<=k<=65535. Zero terms always return zero.
   A proper gcd(k,n) is returned before searching. Result zero means no split.
   span is the number of raw offsets consumed, survivors counts inspected
   offsets after the primary traversal filter, roots counts square tests,
   and blocks counts masks of up to 64 positions. split_offset=UINT32_MAX
   when no square-derived split was reached. */
HyperWord hyper_split(HyperWord n, unsigned k, uint32_t terms, unsigned method,
                      HyperStats *stats);
#endif
