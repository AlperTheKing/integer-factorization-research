#ifndef COLLISION104_SHIFT_H
#define COLLISION104_SHIFT_H
#include <stdint.h>

typedef __uint128_t ShiftWord;
typedef struct {
    unsigned stage, saturation, recovered, square_hit, gcds;
    uint64_t comparisons;
} ShiftStats;

/* Odd 3 <= n < 2^104, 2 <= bound <= 1024, 1 <= span <= 128 for scalar search.
   Policies 0..3 use base 2; 4..7 use the Lucas trace 2/7.
   Low bits select stage one, wheel, signed grid, or wheel then grid.
   8/9 and 10/11 use the same respective groups, fast wheel/grid evaluation,
   and require a power-of-two span from 4 to 8192. In builds with SHIFT_CHIRP,
   12/13 use base 2 with equivalent wheel/grid geometric polynomial evaluation. */
ShiftWord shift_split(ShiftWord n, unsigned bound, unsigned span, unsigned policy, ShiftStats *stats);
#endif
