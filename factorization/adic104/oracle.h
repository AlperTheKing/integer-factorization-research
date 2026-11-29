#include <stdio.h>
#include <stdint.h>
#include <gmp.h>
struct oracle_prime { unsigned p, weight; };
void oracle_scores(const uint8_t *, unsigned);
void oracle_poly(mpz_t, unsigned, unsigned, int64_t, int64_t, uint64_t, unsigned,
                 unsigned, struct oracle_prime *, unsigned, unsigned, uint16_t **, unsigned);
