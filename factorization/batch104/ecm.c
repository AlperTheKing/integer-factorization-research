#include "experiment.h"
#include <flint/fmpz.h>
#include <flint/ulong_extras.h>
#include "microecm_edw.h"
#include "tinyecm.h"
#include "tinyecm_edw.h"

_Static_assert(FLINT_BITS == 64, "64-bit FLINT required");
enum { FIRST_ROUGH_PRIME = 65537 };

#ifdef BATCH104_PROFILE_ECM
EcmEvents ecm_events[4];
#endif

static uint64_t mix64(uint64_t x)
{
    x ^= x >> 30;
    x *= UINT64_C(0xbf58476d1ce4e5b9);
    x ^= x >> 27;
    x *= UINT64_C(0x94d049bb133111eb);
    return x ^ (x >> 31);
}

uint64_t ecm_cofactor_seed(Word n)
{
    uint64_t hi = (uint64_t)(n >> 64);
    return mix64((uint64_t)n ^ mix64(hi + UINT64_C(0x9e3779b97f4a7c15)));
}

int ecm_rough_prime(Word n)
{
    if (n <= UINT64_MAX) return n_is_prime_odd_no_trial((ulong)n);
    fmpz_t z;
    fmpz_init(z);
    fmpz_set_uiui(z, (ulong)(n >> 64), (ulong)n);
    int prime = fmpz_is_prime(z);
    fmpz_clear(z);
    return prime;
}

static Word try_split(Word n, int strategy)
{
    /* Start each backend on a reproducible stream for this live cofactor,
       independent of input order, timing repetitions and strategy. */
    uint64_t hi = (uint64_t)(n >> 64);
    uint64_t seed = ecm_cofactor_seed(n);
    if (hi == 0) return getfactor_uecm_edw((uint64_t)n, 1, &seed);

    static const int targets[] = {0, 0, 24, 26, 29, 31, 32};
    int target = strategy == 7 ? (int)buchstab_target(128u - (unsigned)__builtin_clzll(hi))
                               : targets[strategy];
    mpz_t input, factor;
    mpz_inits(input, factor, NULL);
    word_to_mpz(input, n);
    int found = strategy == 0 ? getfactor_tecm(input, factor, 0, &seed)
                              : getfactor_tecm_edw(input, factor, target, &seed);
    Word split = 1;
    if (found && mpz_cmp_ui(factor, 1) > 0 && mpz_cmp(factor, input) < 0)
        split = word_from_mpz(factor);
    mpz_clears(input, factor, NULL);
    return split;
}

/* All prime factors of the input and its divisors are >= FIRST_ROUGH_PRIME. */
void ecm_rough(Word n, Factors *out, int strategy)
{
    if (!n || (n >> 104) || (unsigned)strategy > 7) abort();
    if (n == 1) return;
    const Word square = (Word)FIRST_ROUGH_PRIME * FIRST_ROUGH_PRIME;
    if (n < square || ecm_rough_prime(n)) {
        factor_add(out, n, 1);
        return;
    }
#ifdef BATCH104_PROFILE_ECM
    unsigned bin = (n >> 96) ? 3 : (n >> 80) ? 2 : (n >> 64) ? 1 : 0;
    EcmEvents *events = &ecm_events[bin];
    ++events->attempts;
#endif
    Word d = try_split(n, strategy);
    if (d <= 1 || d >= n || n % d != 0) {
        back_rough(n, out, 0);
#ifdef BATCH104_PROFILE_ECM
        ++events->fallbacks;
#endif
        return;
    }
#ifdef BATCH104_PROFILE_ECM
    ++events->splits;
#endif
    Word q = n / d;
    /* Under the cube threshold a third prime factor, counted with
       multiplicity, is impossible. A proper split proves both leaves. */
    if (n < square * FIRST_ROUGH_PRIME) {
        factor_add(out, d, 1);
        factor_add(out, q, 1);
        return;
    }
    ecm_rough(d, out, strategy);
    ecm_rough(q, out, strategy);
}
