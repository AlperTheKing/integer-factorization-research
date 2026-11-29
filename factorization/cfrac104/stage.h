#ifndef ASAL_CFRAC_STAGE_H
#define ASAL_CFRAC_STAGE_H

#include <stdint.h>

typedef unsigned __int128 CfWord;

enum { CF_SINGLE = 0, CF_ISOLATED = 1, CF_SHARED = 2 };

typedef struct {
    uint64_t steps, smooth, partials, paired, dependencies;
    uint64_t cross_pairs, cross_dependencies;
    unsigned k[2];
} CfStats;

/* One bounded scalar split. Modes 1 and 2 interleave the same two continued
   fractions, with separate and shared relation collectors respectively.
   Valid range: positive n < 2^104, 31 <= prime_bound <= 251, steps <= 65536.
   Returns zero on exhaustion/invalid arguments or a verified proper divisor. */
CfWord cf_split(CfWord n, unsigned prime_bound, unsigned total_steps,
                unsigned mode, CfStats *stats);

#endif
