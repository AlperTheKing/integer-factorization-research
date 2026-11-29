#ifndef ASAL_ADIC_PLAN_H
#define ASAL_ADIC_PLAN_H
#include "native_api.h"
#include <stdio.h>
#include <gmp.h>

enum { AD_MAX_ENTRIES = 10, AD_MAX_PERIOD = 243, AD_DYADIC_LEVELS = 5 };
typedef struct {
    unsigned p, square, top, sqrt_kn, ainv, period, logp;
    uint16_t bonus[AD_MAX_PERIOD];
} AdicPrime;

typedef struct {
    unsigned odd_count, kn1024, inv1024, log2, dyadic_root[AD_DYADIC_LEVELS][4];
    uint16_t dyadic_bonus[16];
    int64_t cached_a;
    AdicPrime odd[AD_MAX_ENTRIES];
} AdicPlan;

void ad_prepare(AdicPlan *plan, mpz_srcptr kn, const uint16_t *fb,
                const uint8_t *weights, unsigned count, unsigned mode);
void ad_apply(AdicPlan *plan, int64_t a, int64_t b, unsigned disp,
              uint8_t *sieve, unsigned len, unsigned mode);
#endif
