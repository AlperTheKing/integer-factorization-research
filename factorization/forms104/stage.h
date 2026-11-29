#ifndef ASAL_FORMS104_STAGE_H
#define ASAL_FORMS104_STAGE_H

#include <flint/qfb.h>
#include <stdint.h>

typedef __uint128_t FsWord;

typedef struct {
    unsigned split_prime, squares, compositions, reductions;
    unsigned ambiguities, principals, stage2_exponent, checkpoints, direct;
} FsStats;

/* D and seed must be initialized. Zero split_prime means no seed was returned. */
FsWord fs_generator(FsWord n, unsigned k, unsigned generator, fmpz_t D,
                    qfb_t seed, unsigned *split_prime);
FsWord fs_ambiguous_divisor(FsWord n, uint64_t a, int64_t b, FsWord c);

/* n odd, 3 <= n < 2^104. k=1,3,5,7; generator=0..3; bound=32,128;
   stage2=0,1024; engine=0 (FLINT) or 1 (word); depth=0..64. */
FsWord fs_split_depth(FsWord n, unsigned k, unsigned generator, unsigned bound,
                      unsigned stage2, unsigned engine, unsigned depth, FsStats *stats);
FsWord fs_split(FsWord n, unsigned k, unsigned generator, unsigned bound,
                unsigned stage2, unsigned engine, FsStats *stats);

#endif
