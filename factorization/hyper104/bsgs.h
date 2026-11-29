#ifndef ASAL_HYPER104_BSGS_H
#define ASAL_HYPER104_BSGS_H
#include <stddef.h>
#include <stdint.h>
typedef unsigned __int128 BsgsWord;
typedef struct {
    unsigned stride, babies, giants, collisions, square_tests, offset;
} BsgsStats;
/* Single-threaded initialized tables; returned byte count excludes per-call hash.
   Odd 1 < N < 2^104, 0 <= terms <= 2^28. Guaranteed reach for distinct
   prime factors if p+q-ceil(2 sqrt(N)) < terms. Zero denotes a miss. */
size_t bsgs_init(void);
BsgsWord bsgs_split(BsgsWord n, unsigned terms, int wheel, BsgsStats *stats);
#endif
