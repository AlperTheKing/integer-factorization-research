#ifndef ASAL_FIXED_PREFIX_H
#define ASAL_FIXED_PREFIX_H
#include <stdint.h>

enum { PREFIX_STATUS = 79 };
extern unsigned prefix_stage, prefix_remaining, prefix_attempts, prefix_polys;
extern uint64_t prefix_positions, prefix_digest;
static inline void prefix_word(uint64_t word)
{
    prefix_digest = (prefix_digest ^ word) * UINT64_C(1099511628211);
}
#endif
