#include <flint/flint.h>
#include <stdint.h>
#include <stdlib.h>
#include <time.h>

/* PARI's public flags are process-global. Set once on the resident caller
   after the existing bridge has checked the single-engine configuration. */
extern int factor_proven, factor_add_primes;
extern void solver_pari_start(void);

int direct_start(unsigned engine) {
    flint_set_num_threads(1);
    if (engine == 3) return 1;
    if (engine != 4) return 0;
    solver_pari_start();
    factor_proven = 1;
    return factor_proven == 1 && factor_add_primes == 0;
}

uint64_t direct_cpu_ns(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_PROCESS_CPUTIME_ID, &t)) abort();
    return (uint64_t)t.tv_sec * UINT64_C(1000000000) + (uint64_t)t.tv_nsec;
}
