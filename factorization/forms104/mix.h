#ifndef ASAL_FS_MIX_H
#define ASAL_FS_MIX_H

#include "stage.h"

typedef struct {
    unsigned squares, compositions, collisions, generators, direct;
    unsigned term1, term2, product, depth;
} FsMixStats;

/* Term 0 is the identity. Terms 1..16 index four odd exponents
   (1,3,5,7) for each of the first four odd split primes in order. */
FsWord fs_mix(FsWord n, unsigned k, FsMixStats *stats);

#endif
