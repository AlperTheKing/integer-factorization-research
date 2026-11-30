#include <gmp.h>
#include <stdint.h>
#if defined(TIFA)
#include <tifa_factor.h>
#else
#include "siqs.h"
#endif

/* The caller checks primality and multiplication for every engine. */
int range_factor(const mpz_t n, mpz_t p, mpz_t q) {
#if defined(TIFA)
    mpz_array_t *f = alloc_mpz_array(8);
    uint32_array_t *mult = alloc_uint32_array(8);
    const tifa_options_t opt = {.threads=1, .hint=TIFA_FACTOR_RANDOM};
    const ecode_t status = tifa_factor(f, mult, n, FIND_COMPLETE_FACTORIZATION, &opt);
    const int ok = status == COMPLETE_FACTORIZATION_FOUND && f->length == 2 &&
                   mult->length == 2 && mult->data[0] == 1 && mult->data[1] == 1;
    if (ok) {mpz_set(p, f->data[0]); mpz_set(q, f->data[1]);}
    free_mpz_array(f);
    free_uint32_array(mult);
#else
    uint32_t count = 0;
#if defined(MAINLINE)
    mpz_t *f = gmp_siqs(n, &count, 0, 0, 1, 0);
#else
    mpz_t *f = gmp_siqs(n, &count, 0, 0);
#endif
    const int ok = count == 2;
    if (ok) {mpz_set(p, f[0]); mpz_set(q, f[1]);}
    gmp_siqs_free(f, count);
#endif
    return ok;
}
