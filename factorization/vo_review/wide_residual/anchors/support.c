/* Exact support of packed 128-bit positive quotients in a fixed, square-free
   product of factor-base primes. Each byte returned is a smoothness flag. */
#include <stdint.h>
#include <stdlib.h>
#include <gmp.h>

void smooth_support(const char *product_hex, const unsigned char *values,
                    size_t count, unsigned char *out) {
    mpz_t product, value, g;
    mpz_inits(product, value, g, NULL);
    if (mpz_set_str(product, product_hex, 16)) abort();
    for (size_t i = 0; i < count; i++) {
        mpz_import(value, 16, -1, 1, 0, 0, values + 16*i);
        if (mpz_sgn(value) == 0) abort();
        mpz_gcd(g, product, value);
        while (mpz_cmp_ui(g, 1) > 0) {
            mpz_divexact(value, value, g);
            mpz_gcd(g, g, value);
        }
        out[i] = mpz_cmp_ui(value, 1) == 0;
    }
    mpz_clears(product, value, g, NULL);
}
