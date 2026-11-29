/* Build alongside support.c, linking GMP. The oracle uses mpz_nextprime
   and mpz_remove and shares no prime, inverse or grouping tables with it. */
#include <gmp.h>
#include <limits.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { COUNT = 168 };
void support_init(void);
void support_clear(void);
void support_factor(uint16_t exp[COUNT], mpz_t residual, const mpz_t input, int inverse_mode);

static mpz_t primes[COUNT];
static size_t cases;

static void check(const mpz_t n, const char *family)
{
    mpz_t expected, input, output;
    mpz_inits(expected, input, output, NULL);
    mpz_set(expected, n);
    uint16_t powers[COUNT], found[COUNT];
    for (size_t i = 0; i < COUNT; ++i) {
        mp_bitcnt_t e = mpz_remove(expected, expected, primes[i]);
        if (e > UINT16_MAX) abort();
        powers[i] = (uint16_t)e;
    }
    for (int mode = 0; mode <= 1; ++mode) {
        for (int alias = 0; alias <= 1; ++alias) {
            memset(found, 0xff, sizeof(found));
            mpz_set(input, n);
            mpz_set_si(output, -17);
            mpz_ptr dst = alias ? input : output;
            support_factor(found, dst, input, mode);
            if (mpz_cmp(dst, expected) || memcmp(found, powers, sizeof(found)) ||
                (!alias && mpz_cmp(input, n))) {
                fprintf(stderr, "%s case %zu, %zu input bits, mode %d, alias %d\n",
                        family, cases, mpz_sizeinbase(n, 2), mode, alias);
                exit(EXIT_FAILURE);
            }
        }
    }
    ++cases;
    mpz_clears(expected, input, output, NULL);
}

/* Force terminal carry c in the first full 64-bit block by selecting odd n
   just below R = 2^(64*len) with n = -c R mod m. The cofactor can then
   require multiplying the inverse quotient by a proper divisor of m. */
static void test_carries(void)
{
    unsigned long m = 1;
    for (unsigned i = 1; i < COUNT; ++i) {
        unsigned long p = mpz_get_ui(primes[i]);
        if (m > ULONG_MAX / p) break;
        m *= p;
    }
    const unsigned long carries[] = {0, 1, 2, 3, 5 * 7, 3 * 11 * 13,
                                     m / 3, m / 5, m / 7, m - 3, m - 1};
    mpz_t radix, n, tmp;
    mpz_inits(radix, n, tmp, NULL);
    for (unsigned len = 1; len <= 12; ++len) {
        mpz_set_ui(radix, 0);
        mpz_setbit(radix, 64 * len);
        for (size_t k = 0; k < sizeof(carries) / sizeof(*carries); ++k) {
            mpz_sub_ui(n, radix, 1);
            mpz_mul_ui(tmp, radix, carries[k]);
            mpz_add(tmp, tmp, n);
            mpz_sub_ui(n, n, mpz_fdiv_ui(tmp, m));
            if (mpz_even_p(n)) {
                /* For a single limb some carry classes have no positive
                   odd representative below R. Longer widths cover all c. */
                if (mpz_cmp_ui(n, m) <= 0) continue;
                mpz_sub_ui(n, n, m);
            }
            if (mpz_sgn(n) <= 0 || mpz_size(n) != len) abort();
            check(n, "prescribed carry");
        }
    }
    mpz_clears(radix, n, tmp, NULL);
}

int main(void)
{
    mpz_t n, base;
    mpz_inits(n, base, NULL);
    mpz_set_ui(base, 1);
    for (size_t i = 0; i < COUNT; ++i) {
        mpz_init(primes[i]);
        mpz_nextprime(primes[i], base);
        mpz_set(base, primes[i]);
    }
    if (mpz_cmp_ui(primes[COUNT - 1], 997)) abort();
    support_init();
    for (unsigned i = 1; i <= 8192; ++i) {
        mpz_set_ui(n, i);
        check(n, "exhaustive");
    }
    test_carries();
    for (unsigned k = 1; k <= 16; ++k) {
        mpz_set_ui(n, 0);
        mpz_setbit(n, 64 * k);
        mpz_sub_ui(n, n, 4);
        for (unsigned j = 0; j <= 8; ++j) {
            check(n, "word boundary");
            mpz_add_ui(n, n, 1);
        }
    }
    const unsigned exponents[] = {1, 2, 3, 6, 7, 8, 15, 16, 31, 32, 63, 64, 127};
    for (size_t i = 0; i < COUNT; ++i) {
        for (size_t j = 0; j < sizeof(exponents) / sizeof(*exponents); ++j) {
            mpz_pow_ui(n, primes[i], exponents[j]);
            mpz_mul_ui(n, n, 1009 * 1013);
            check(n, "prime powers with composite cofactor");
        }
    }
    for (unsigned row = 0; row < 3; ++row) {
        mpz_set_ui(n, row == 0 ? 1 : 1009 * 1013);
        for (size_t i = 0; i < COUNT; ++i) {
            unsigned long e = row == 0 ? 1 : (i + row) % 17;
            mpz_pow_ui(base, primes[i], e);
            mpz_mul(n, n, base);
        }
        check(n, "dense product with regrouping");
    }
    /* uint16 endpoint, including repeated saturation on the final level. */
    for (unsigned i = 0; i < 2; ++i) {
        mpz_pow_ui(n, primes[i], UINT16_MAX);
        mpz_mul_ui(n, n, 1009);
        check(n, "maximum exponent");
    }
    mpz_ui_pow_ui(n, 997, 4095);
    mpz_mul_ui(n, n, 1013);
    check(n, "repeated saturation for largest prime");
    gmp_randstate_t rng;
    gmp_randinit_mt(rng);
    gmp_randseed_ui(rng, 20261129);
    for (unsigned i = 0; i < 512; ++i) {
        unsigned bits = 1 + gmp_urandomm_ui(rng, 4096);
        if (i % 2) mpz_urandomb(n, rng, bits);
        else mpz_rrandomb(n, rng, bits);
        mpz_setbit(n, bits - 1);
        for (unsigned j = 0; j < i % 25; ++j) {
            unsigned pos = gmp_urandomm_ui(rng, COUNT);
            mpz_mul(n, n, primes[pos]);
        }
        check(n, "seeded mixed inputs");
    }
    gmp_randclear(rng);
    support_clear();
    for (size_t i = 0; i < COUNT; ++i) mpz_clear(primes[i]);
    mpz_clears(n, base, NULL);
    printf("%zu inputs, %zu calls, 168 exponents and cofactor checked per call\n",
           cases, 4 * cases);
    return 0;
}
