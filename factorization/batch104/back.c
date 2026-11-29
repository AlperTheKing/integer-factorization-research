#include "experiment.h"
#include <flint/fmpz.h>
#include <flint/fmpz_factor.h>
#include <flint/ulong_extras.h>
#include <pari/pari.h>

_Static_assert(FLINT_BITS == 64 && BITS_IN_LONG == 64, "64-bit libraries required");
enum { TRIAL_TREE_PRIMES = 3512, TRIAL_ALL_PRIMES = 6542 };

void back_init(void)
{
    flint_set_num_threads(1);
    pari_init(16UL << 20, 500000);
    sd_nbthreads("1", d_SILENT);
    sd_factor_proven("1", d_SILENT);
    sd_factor_add_primes("0", d_SILENT);
    if (mt_nbthreads() != 1 || flint_get_num_threads() != 1 ||
        !factor_proven || factor_add_primes) abort();
}

void back_clear(void)
{
    pari_close();
}

static Word from_fmpz(const fmpz_t z)
{
    ulong hi, lo;
    fmpz_get_uiui(&hi, &lo, z);
    return ((Word)hi << 64) | lo;
}

static void flint_full(Word n, Factors *out, int rough)
{
    if (n <= UINT64_MAX) {
        n_factor_t factors;
        n_factor(&factors, (ulong)n, 1);
        for (int j = 0; j < factors.num; ++j)
            factor_add(out, factors.p[j], factors.exp[j]);
        return;
    }

    fmpz_t input;
    fmpz_factor_t factors;
    fmpz_init(input);
    fmpz_factor_init(factors);
    fmpz_set_uiui(input, (ulong)(n >> 64), (ulong)n);
    /* no_trial appends to the fresh, empty factors object. */
    if (rough) fmpz_factor_no_trial(factors, input);
    else fmpz_factor(factors, input);
    for (slong j = 0; j < factors->num; ++j)
        factor_add(out, from_fmpz(factors->p + j), factors->exp[j]);
    fmpz_factor_clear(factors);
    fmpz_clear(input);
}

static Word from_pari(GEN p)
{
    Word value = (ulong)*int_W(p, 0);
    if (lgefint(p) > 3) value |= (Word)(ulong)*int_W(p, 1) << 64;
    return value;
}

static void pari_full(Word n, Factors *out)
{
    pari_sp mark = avma;
    if (n <= UINT64_MAX) {
        GEN result = factoru((ulong)n);
        GEN primes = gel(result, 1), exponents = gel(result, 2);
        for (long i = 1; i < lg(primes); ++i)
            factor_add(out, (ulong)primes[i], (unsigned)exponents[i]);
    } else {
        GEN result = factorint(uutoi((ulong)(n >> 64), (ulong)n), 0);
        GEN primes = gel(result, 1), exponents = gel(result, 2);
        for (long i = 1; i < lg(primes); ++i)
            factor_add(out, from_pari(gel(primes, i)), (unsigned)itou(gel(exponents, i)));
    }
    set_avma(mark);
}

void back_factor(Word n, Factors *out, int use_pari)
{
    if (!n || (n >> 104)) abort();
    if (n == 1) return;
    if (use_pari) pari_full(n, out);
    else flint_full(n, out, 0);
}

void back_rough(Word n, Factors *out, int use_pari)
{
    if (!n || (n >> 104)) abort();
    if (n == 1) return;
    if (n < (Word)65537 * 65537) {
        factor_add(out, n, 1);
        return;
    }
    if (!use_pari) {
        flint_full(n, out, 1);
        return;
    }
    /* PARI's incremental factoring API requires a writable composite
       with no prime factor <= 2^14. Prove primality first; the caller
       has already excluded every prime through 65521. */
    pari_sp mark = avma;
    GEN z = uutoi((ulong)(n >> 64), (ulong)n);
    if (ifac_isprime(z)) {
        factor_add(out, n, 1);
    } else {
        GEN part = ifac_start(z, 0), p;
        long e;
        while (ifac_next(&part, &p, &e))
            factor_add(out, from_pari(p), (unsigned)e);
    }
    set_avma(mark);
}

void back_trial(Word n, Factors *out)
{
    if (!n || (n >> 104)) abort();
    if (n == 1) return;
    fmpz_t z;
    fmpz_factor_t factors;
    fmpz_init(z);
    fmpz_factor_init(factors);
    fmpz_set_uiui(z, (ulong)(n >> 64), (ulong)n);

    /* This FLINT version supports at most 3512 primes in its product tree.
       An incomplete tree result appends the unfactored cofactor. */
    int complete = fmpz_factor_trial(factors, z, TRIAL_TREE_PRIMES);
    slong used = factors->num;
    Word rest = 1;
    if (!complete) {
        if (used < 1 || factors->exp[used - 1] != 1) abort();
        rest = from_fmpz(factors->p + --used);
    }
    for (slong j = 0; j < used; ++j)
        factor_add(out, from_fmpz(factors->p + j), factors->exp[j]);
    if (!complete) {
        fmpz_set_uiui(z, (ulong)(rest >> 64), (ulong)rest);
        /* trial_range omits its unfinished cofactor. Its small-word fast
           path may also return a complete factorization beyond the band. */
        complete = fmpz_factor_trial_range(factors, z, TRIAL_TREE_PRIMES,
                                           TRIAL_ALL_PRIMES - TRIAL_TREE_PRIMES);
        for (slong j = 0; j < factors->num; ++j) {
            Word p = from_fmpz(factors->p + j);
            ulong exp = factors->exp[j];
            factor_add(out, p, exp);
            if (!complete)
                for (ulong k = 0; k < exp; ++k) rest /= p;
        }
        if (!complete) back_rough(rest, out, 0);
    }
    fmpz_factor_clear(factors);
    fmpz_clear(z);
}
