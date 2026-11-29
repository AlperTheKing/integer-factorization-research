#ifndef ASAL_FS_CUBE_H
#define ASAL_FS_CUBE_H

#include "stage.h"
typedef struct {
    unsigned squares, compositions, collisions, lifts, direct;
    int coefficients[4];
} FsCubeStats;

/* Complete coefficient box [-width,width]^4, using the first four split forms
   for one discriminant and B=32,128 or 512. Returns a checked proper divisor. */
FsWord fs_cube(FsWord n,unsigned k,unsigned bound,unsigned width,FsCubeStats *stats);
#endif
