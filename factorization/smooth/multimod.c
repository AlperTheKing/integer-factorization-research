/* Single-threaded FLINT multi-remainder baselines for positive inputs. */
#include <limits.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#include <gmp.h>
#include <flint/fmpz.h>

enum { PRIME_COUNT = 168, BOUND = 997 };

static struct {
    fmpz_comb_t comb[2];
    fmpz_comb_temp_t temp[2];
    mpz_t prime_z[PRIME_COUNT], product;
    ulong primes[PRIME_COUNT], inverse[PRIME_COUNT], max_quot[PRIME_COUNT];
    ulong square_max_quot[PRIME_COUNT];
} work;

void multimod_init(void)
{
    unsigned char marked[BOUND + 1] = {0};
    ulong cubes[PRIME_COUNT];
    unsigned count = 0;
    for (ulong p = 2; p <= BOUND; ++p) {
        if (marked[p])
            continue;
        if (count == PRIME_COUNT)
            abort();
        work.primes[count] = p;
        cubes[count] = p * p * p;
        work.max_quot[count] = ULONG_MAX / p;
        work.square_max_quot[count] = ULONG_MAX / (p * p);
        mpz_init_set_ui(work.prime_z[count], p);
        if (p != 2) {
            ulong x = 1;
            for (size_t bits = 1; bits < CHAR_BIT * sizeof(x); bits *= 2)
                x *= 2 - p * x;
            work.inverse[count] = x;
        }
        ++count;
        for (ulong j = p * p; j <= BOUND; j += p)
            marked[j] = 1;
    }
    if (count != PRIME_COUNT)
        abort();
    mpz_init(work.product);
    for (int cubes_mode = 0; cubes_mode < 2; ++cubes_mode) {
        const ulong *moduli = cubes_mode ? cubes : work.primes;
#ifdef FMPZ_COMB_MOD
        fmpz_comb_init2(work.comb[cubes_mode], moduli, PRIME_COUNT, FMPZ_COMB_MOD);
#else
        fmpz_comb_init(work.comb[cubes_mode], moduli, PRIME_COUNT);
#endif
        fmpz_comb_temp_init(work.temp[cubes_mode], work.comb[cubes_mode]);
    }
}

void multimod_clear(void)
{
    for (int i = 0; i < 2; ++i) {
        fmpz_comb_temp_clear(work.temp[i]);
        fmpz_comb_clear(work.comb[i]);
    }
    for (unsigned i = 0; i < PRIME_COUNT; ++i)
        mpz_clear(work.prime_z[i]);
    mpz_clear(work.product);
}

void multimod_factor(uint16_t exp[PRIME_COUNT], mpz_t residual, const mpz_t input, int cubes)
{
    const int mode = cubes != 0;
    fmpz_t view;
    ulong residues[PRIME_COUNT];
    ulong word_product = 1;
    int spilled = 0;
    if (mpz_sgn(input) <= 0)
        abort();
    fmpz_init_set_readonly(view, input);
    fmpz_multi_mod_ui(residues, view, work.comb[mode], work.temp[mode]);
    fmpz_clear_readonly(view);
    mpz_set(residual, input);
    memset(exp, 0, sizeof(*exp) * PRIME_COUNT);

    for (unsigned i = 0; i < PRIME_COUNT; ++i) {
        const ulong r = residues[i];
        if (r == 0) {
            mp_bitcnt_t v = mpz_remove(residual, residual, work.prime_z[i]);
            if (v > UINT16_MAX)
                abort();
            exp[i] = (uint16_t)v;
        } else if (mode) {
            const ulong p = work.primes[i];
            if (p == 2) {
                if (r & 1)
                    continue;
                exp[i] = (r & 2) ? 1 : 2;
            } else {
                /* For odd p, r / p is exact iff r * inverse <= floor(MAX/p). */
                const ulong q = r * work.inverse[i];
                if (q > work.max_quot[i])
                    continue;
                exp[i] = q * work.inverse[i] <= work.max_quot[i] ? 2 : 1;
            }
            const ulong factor = (exp[i] == 1) ? p : p * p;
            const ulong limit = (exp[i] == 1) ? work.max_quot[i] : work.square_max_quot[i];
            if (word_product > limit) {
                if (spilled)
                    mpz_mul_ui(work.product, work.product, word_product);
                else
                    mpz_set_ui(work.product, word_product);
                spilled = 1;
                word_product = 1;
            }
            word_product *= factor;
        }
    }
    if (spilled) {
        mpz_mul_ui(work.product, work.product, word_product);
        mpz_divexact(residual, residual, work.product);
    } else if (word_product > 1) {
        mpz_divexact_ui(residual, residual, word_product);
    }
}
