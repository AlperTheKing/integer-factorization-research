#include <stdint.h>
#include <gmp.h>
#include "siqs.h"

typedef struct { uint64_t w[4]; } words4;

words4 measure_msiqs(words4 input) {
    words4 out = {{0}};
    mpz_t n;
    mpz_init(n);
    mpz_import(n, 4, -1, sizeof(uint64_t), 0, 0, input.w);
    uint32_t count = 0;
    mpz_t *factors = gmp_siqs(n, &count, 2, 0, 1, 0);
    if (factors && count == 2 && mpz_sgn(factors[0]) > 0 &&
        mpz_sizeinbase(factors[0], 2) <= 256) {
        size_t length;
        mpz_export(out.w, &length, -1, sizeof(uint64_t), 0, 0, factors[0]);
    }
    if (factors) gmp_siqs_free(factors, count);
    mpz_clear(n);
    return out;
}
