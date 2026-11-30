#ifndef POWER_DRIVER_H
#define POWER_DRIVER_H
#include <gmp.h>

struct entry { mpz_t p; unsigned long e; };

void pp_pari_init(void);
long pp_pari(mpz_ptr base, mpz_srcptr n);
long pp_pari_factor(struct entry **items, mpz_srcptr n);
void pp_pari_clear(void);
#endif
