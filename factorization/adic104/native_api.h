#ifndef ASAL_ADIC_API_H
#define ASAL_ADIC_API_H
#include <stdint.h>

typedef struct {
    uint64_t attempts, polys, positions, survivors;
} AdicStats;

/* 0 disabled. 1/2 odd only, 3/4 both, 5/6 dyadic only.
   In each pair the lower mode marks individual powers. */
extern _Thread_local unsigned ad_mode, ad_tighten;
extern _Thread_local AdicStats ad_stats;
#endif
