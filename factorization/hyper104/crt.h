#ifndef ASAL_HYPER_CRT_H
#define ASAL_HYPER_CRT_H
#include <stddef.h>
#include <stdint.h>

typedef __uint128_t CrtWord;
typedef struct {
    uint64_t left, right, intervals, candidates, roots;
    uint32_t offset;
} CrtStats;

/* Odd nonsquare N of up to 104 bits; k=1. Every method searches the same
   offsets [0,terms). Methods 0/1 materialize the local CRT lists, 2/3 scale
   canonical lists. Methods 0/2 use a sorted list, 1/3 a word index. Method
   4 intersects two periodic quotient bitsets without building a right list.
   Method 5 also intersects a modulo-667 bitset, after crt_extended_init(). */
size_t crt_init(void);
/* Call after crt_init(). Reports extension-only table bytes. Repeated calls
   reuse the tables. crt_clear() releases both sets of tables. */
size_t crt_extended_init(void);
void crt_clear(void);
CrtWord crt_split(CrtWord n, uint32_t terms, unsigned method, CrtStats *stats);
#endif
