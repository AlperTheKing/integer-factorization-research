#ifndef ASAL_ADIC_CHECK_H
#define ASAL_ADIC_CHECK_H
#include "native_plan.h"

void ad_audit(unsigned kernel, mpz_srcptr kn, const uint16_t *fb, const uint8_t *weights,
              unsigned count, int64_t a, int64_t b, unsigned disp, unsigned len,
              const uint8_t *stock, const uint8_t *floor, AdicPlan *live);
#endif
