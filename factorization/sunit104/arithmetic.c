/* Exact arithmetic for the Rust S-unit relation search. One context per worker. */
#include <limits.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#include <flint/fmpz.h>
#include <flint/fmpz_lll.h>
#include <flint/fmpz_mat.h>
#include <gmp.h>
#include <mpfr.h>

_Static_assert(FLINT_BITS == 64 && ULONG_MAX == UINT64_MAX, "64-bit FLINT/GMP ABI");

void sunit_log(const char *hex, unsigned shift, uint64_t words[2])
{
    /* Invalid inputs or values exceeding 128 bits produce two zero words. */
    words[0] = words[1] = 0;
    mpz_t n, lower_int, upper_int;
    mpz_inits(n, lower_int, upper_int, NULL);
    if (mpz_set_str(n, hex, 16) != 0 || mpz_sgn(n) <= 0) goto finish;
    if (mpz_cmp_ui(n, 1) == 0 || shift >= 128) goto finish;
    mpfr_t lower, upper;
    mpfr_init2(lower, 192);
    mpfr_init2(upper, 192);
    for (;;) {
        /* Avoid double rounding at a nearly half-integral scaled logarithm. */
        mpfr_set_z(lower, n, MPFR_RNDD);
        mpfr_set_z(upper, n, MPFR_RNDU);
        mpfr_log2(lower, lower, MPFR_RNDD);
        mpfr_log2(upper, upper, MPFR_RNDU);
        mpfr_mul_2ui(lower, lower, shift, MPFR_RNDD);
        mpfr_mul_2ui(upper, upper, shift, MPFR_RNDU);
        mpfr_get_z(lower_int, lower, MPFR_RNDN);
        mpfr_get_z(upper_int, upper, MPFR_RNDN);
        if (mpz_cmp(lower_int, upper_int) == 0) break;
        mpfr_prec_t prec = mpfr_get_prec(lower) * 2;
        mpfr_set_prec(lower, prec);
        mpfr_set_prec(upper, prec);
    }
    if (mpz_sizeinbase(lower_int, 2) <= 128)
        mpz_export(words, NULL, -1, sizeof(*words), 0, 0, lower_int);
    mpfr_clears(lower, upper, (mpfr_ptr)0);
finish:
    mpz_clears(n, lower_int, upper_int, NULL);
}

int sunit_reduce(unsigned d, const int64_t *left, const uint64_t *last_pairs,
                 int64_t *out)
{
    if (!d || !left || !last_pairs || !out) return 0;
    fmpz_mat_t basis;
    fmpz_mat_init(basis, d, (slong)d + 1);
    for (size_t i = 0; i < d; i++) {
        for (size_t j = 0; j < d; j++)
            fmpz_set_si(fmpz_mat_entry(basis, i, j), left[i*d+j]);
        fmpz_set_signed_uiui(fmpz_mat_entry(basis, i, d),
                             last_pairs[2*i+1], last_pairs[2*i]);
    }
    fmpz_lll_t settings;
    fmpz_lll_context_init(settings, 0.99, 0.51, Z_BASIS, APPROX);
    fmpz_lll(basis, NULL, settings);
    int fits = 1;
    for (size_t i = 0; i < d && fits; i++)
        for (size_t j = 0; j <= d && fits; j++)
            fits = fmpz_fits_si(fmpz_mat_entry(basis, i, j));
    if (fits)
        for (size_t i = 0; i < d; i++)
            for (size_t j = 0; j <= d; j++)
                out[i*((size_t)d+1)+j] = fmpz_get_si(fmpz_mat_entry(basis, i, j));
    fmpz_mat_clear(basis);
    return fits;
}

typedef struct {
    mpz_t n, u, v, z, p, power;
} sunit_ctx;

void sunit_free(void *ptr)
{
    sunit_ctx *c = ptr;
    if (c) {
        mpz_clears(c->n, c->u, c->v, c->z, c->p, c->power, NULL);
        free(c);
    }
}

void *sunit_context(const char *hex)
{
    sunit_ctx *c = malloc(sizeof(*c));
    if (!c) return NULL;
    mpz_inits(c->n, c->u, c->v, c->z, c->p, c->power, NULL);
    if (!hex || mpz_set_str(c->n, hex, 16) != 0 || mpz_cmp_ui(c->n, 2) < 0
             || mpz_sizeinbase(c->n, 2) > 128) {
        sunit_free(c);
        return NULL;
    }
    return c;
}

int sunit_relation(void *ptr, const uint32_t *primes, unsigned nprimes,
                   const int32_t *exps, unsigned forced_mod, int32_t *diff,
                   int *negative, uint32_t *residual_bits)
{
    sunit_ctx *c = ptr;
    if (!c || !negative || !residual_bits ||
        (nprimes && (!primes || !exps || !diff))) return -1;
    *negative = 0;
    *residual_bits = 0;
    mpz_set_ui(c->u, 1);
    mpz_set_ui(c->v, 1);
    for (unsigned i = 0; i < nprimes; i++) {
        if (primes[i] < 2) return -1;
        int64_t e = exps[i];
        if (!e) continue;
        mpz_ui_pow_ui(c->power, primes[i], (unsigned long)(e < 0 ? -e : e));
        mpz_ptr side = e > 0 ? c->u : c->v;
        mpz_mul(side, side, c->power);
    }
    mpz_set(c->z, c->u);
    mpz_submul(c->z, c->n, c->v);
    if (forced_mod > 1 && !mpz_divisible_ui_p(c->z, forced_mod)) return -1;
    int sign = mpz_sgn(c->z);
    if (!sign) return 0;
    *negative = sign < 0;
    mpz_abs(c->z, c->z);
    for (unsigned i = 0; i < nprimes; i++) {
        mpz_set_ui(c->p, primes[i]);
        mp_bitcnt_t valuation = mpz_remove(c->z, c->z, c->p);
        int64_t numerator = exps[i] > 0 ? exps[i] : 0;
        if (valuation > (mp_bitcnt_t)(numerator - INT32_MIN)) return -1;
        diff[i] = (int32_t)(numerator - (int64_t)valuation);
    }
    size_t bits = mpz_sizeinbase(c->z, 2);
    if (bits > UINT32_MAX) return -1;
    *residual_bits = (uint32_t)bits;
    return mpz_cmp_ui(c->z, 1) == 0;
}

int sunit_split(void *ptr, const uint32_t *primes, unsigned count,
                const int64_t *even_diff, char factor_hex[40])
{
    sunit_ctx *c = ptr;
    if (!c || !factor_hex || (count && (!primes || !even_diff))) return -1;
    factor_hex[0] = '\0';
    mpz_set_ui(c->u, 1);
    mpz_set_ui(c->v, 1);
    for (unsigned i = 0; i < count; i++) {
        if (primes[i] < 2 || even_diff[i] % 2 != 0) return -1;
        int64_t half = even_diff[i] / 2;
        if (half == 0) continue;
        mpz_set_ui(c->p, primes[i]);
        mpz_powm_ui(c->power, c->p, (unsigned long)(half < 0 ? -half : half), c->n);
        mpz_ptr side = half > 0 ? c->u : c->v;
        mpz_mul(side, side, c->power);
        mpz_mod(side, side, c->n);
    }
    mpz_sub(c->z, c->u, c->v);
    mpz_gcd(c->z, c->z, c->n);
    if (mpz_cmp_ui(c->z, 1) == 0 || mpz_cmp(c->z, c->n) == 0) return 0;
    mpz_get_str(factor_hex, 16, c->z);
    return 1;
}
