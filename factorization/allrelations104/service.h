#ifndef ASAL_ANCHORED_DLP_H
#define ASAL_ANCHORED_DLP_H
#include "../cfrac104/fused_bench_hook.h"

typedef struct {
    uint64_t attempts, polys, visits, inspected, wide, one, two, square, native, online;
} ServiceStats;

extern unsigned service_cap, service_degree;
extern ServiceStats service_stats;

int service_begin(const mpz_t n, unsigned k, const unsigned *primes, unsigned count, double scale);
int service_scan(uint64_t a, int64_t b, const uint8_t *score, unsigned size, unsigned disp,
                 const uint8_t *active, unsigned pool);
void service_end(void);
#endif
