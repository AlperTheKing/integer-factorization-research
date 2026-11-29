/* The scalar backend is compiled from unmodified YAFU microecm.c. */
#include <stdint.h>
#include "microecm.h"
#ifdef WORD56_EDW
#include "microecm_edw.h"
#endif

#ifdef WORD56_MIX
/* Common random numbers let each policy try the same curves on the same
   residual, independent of which earlier inputs entered its ECM branch. */
static uint64_t curve_seed(uint64_t n)
{
    uint64_t x = n + UINT64_C(0x9e3779b97f4a7c15);
    x = (x ^ (x >> 30)) * UINT64_C(0xbf58476d1ce4e5b9);
    x = (x ^ (x >> 27)) * UINT64_C(0x94d049bb133111eb);
    return x ^ (x >> 31);
}
#endif

uint64_t word56_ecm(uint64_t n)
{
    /* The benchmark is single-threaded. The upstream API keeps one RNG state
       across calls. Its arbitrary-input mode also tries two short curves,
       since the front end only excludes primes through 149. */
#ifdef WORD56_MIX
    uint64_t random_state = curve_seed(n);
#else
    static uint64_t random_state;
#endif
    if (n < 4 || n > (UINT64_C(1) << 56)) return 0;
    uint64_t d = getfactor_uecm(n, 1, &random_state);
    return d > 1 && d < n && n % d == 0 ? d : 0;
}

#ifdef WORD56_EDW
uint64_t word56_ecm_edw(uint64_t n)
{
#ifdef WORD56_MIX
    uint64_t random_state = curve_seed(n);
#else
    static uint64_t random_state;
#endif
    if (n < 4 || n > (UINT64_C(1) << 56)) return 0;
    uint64_t d = getfactor_uecm_edw(n, 1, &random_state);
    return d > 1 && d < n && n % d == 0 ? d : 0;
}
#endif
