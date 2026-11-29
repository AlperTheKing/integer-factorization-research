#ifndef WORD56_PROFILE_H
#define WORD56_PROFILE_H

#if defined(WORD56_MIX) && (!defined(WORD56_BAND) || !defined(WORD56_EDW))
#error "WORD56_MIX requires WORD56_BAND and WORD56_EDW"
#endif

#ifdef WORD56_PROFILE
#include <stdint.h>
/* Only counts events in our front end. The external libraries are opaque.
   Saturation and ordinary hits count terminal outcomes of the main ladder. */
struct word56_counts {
    uint64_t split_calls, scalar_attempts, lucas_attempts, ordinary_hits;
    uint64_t saturations, recovery_hits, brent_calls, brent_hits;
    uint64_t squfof_calls, squfof_hits, fallback_calls;
#ifdef WORD56_BAND
    uint64_t band_calls, band_hits, ecm_calls, ecm_hits;
    uint64_t inherited_band_skips, direct_prime_pairs;
#endif
};
extern struct word56_counts word56_counts;
#define W56_COUNT(field) ((void)++word56_counts.field)
#define W56_COUNT_IF(test, field) ((void)(word56_counts.field += (test) != 0))
#else
#define W56_COUNT(field) ((void)0)
#define W56_COUNT_IF(test, field) ((void)0)
#endif

#endif
