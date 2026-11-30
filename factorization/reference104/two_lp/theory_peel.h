#ifndef THEORY_PEEL_H
#define THEORY_PEEL_H
#include <stdint.h>
#include <stddef.h>
/* LP64. A zero residue signals an unavailable/oversize input. 1..4 passes.
   Output kind 0: no row, 1: exact labels, 2: private opaque (1,r).
   Distinct non-null caller-owned output buffers each have n elements.
   stats has 32 words. Returns 1 on success; accepts n=0 with valid pointers. */
int theory_peel(const uint64_t *rest,size_t n,uint64_t P,uint64_t L,uint64_t R,
                unsigned passes,uint64_t *lp1,uint64_t *lp2,uint8_t *kind,uint64_t *stats);
#endif
