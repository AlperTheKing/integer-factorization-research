#ifndef ASAL_COLLISION104_STAGE_H
#define ASAL_COLLISION104_STAGE_H
#include <stddef.h>
#include <stdint.h>

typedef __uint128_t CollisionWord;
enum { COLLISION_PAIRS=43, COLLISION_MAX_TERMS=1u<<24 };
typedef struct {
    uint64_t terms, gcds, saturations, square_tests, products, convolutions;
    unsigned pairs, hit_a, hit_b, hit_offset;
    size_t scratch_bytes;
} CollisionStats;
/* A bounded stage for odd 1<N<2^104. Returns a proper divisor or zero.
   Inspect the first 'pairs' coprime ordered coefficient pairs in [1,8]^2,
   sorted by (a*b,a,b). Each pair tests j in [0,terms).
   Methods 0,1,2 are direct gcd, 32-term product, and whole-pair product.
   Method 3 uses geometric multipoint evaluation per pair. Method 4
   collects all pairs into a common polynomial. A proper collective gcd
   may leave hit_a and hit_b at zero. hit_offset is UINT_MAX
   if the search misses or a product gcd succeeds without localization. */
CollisionWord collision_split(CollisionWord n, unsigned pairs, unsigned terms,
                              unsigned method, CollisionStats *stats);
#endif
