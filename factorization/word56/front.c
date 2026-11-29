/* Shared single-word pipelines for complete factorization of benchmark inputs. */
#include <flint/ulong_extras.h>
#include <stdint.h>
#include <stdlib.h>
#include "profile.h"

_Static_assert(FLINT_BITS == 64, "word56 requires 64-bit FLINT");

extern uint64_t word56_ladder(uint64_t n, int variant);
#ifdef WORD56_BAND
extern uint64_t word56_band(uint64_t n, int product);
extern uint64_t word56_ecm(uint64_t n);
enum { BAND_NEXT_PRIME = 8209 };
#ifdef WORD56_EDW
extern uint64_t word56_ecm_edw(uint64_t n);
#ifdef WORD56_MIX
enum { LAST_MODE = 13 };
static const uint64_t edwards_threshold = UINT64_C(1) << 52;
#else
enum { LAST_MODE = 10 };
#endif
#else
enum { LAST_MODE = 9 };
#endif
#else
enum { LAST_MODE = 4 };
#endif

static const unsigned char small_primes[] = {
    3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59,
    61, 67, 71, 73, 79, 83, 89, 97, 101, 103, 107, 109, 113, 127,
    131, 137, 139, 149
};
enum { SMALL_COUNT = sizeof(small_primes) / sizeof(small_primes[0]) };
static ulong inverse[SMALL_COUNT], largest_quotient[SMALL_COUNT];

void front_init(void)
{
    for (size_t i = 0; i < SMALL_COUNT; ++i) {
        ulong p = small_primes[i], x = 1;
        for (unsigned j = 0; j < 6; ++j)
            x *= 2 - p * x;
        inverse[i] = x;
        largest_quotient[i] = UINT64_MAX / p;
    }
}

size_t front_bytes(void)
{
    return sizeof(small_primes) + sizeof(inverse) + sizeof(largest_quotient);
}

#ifdef WORD56_BAND
static ulong try_ecm(ulong n, int edwards)
{
    W56_COUNT(ecm_calls);
#ifdef WORD56_EDW
    ulong f = edwards ? word56_ecm_edw(n) : word56_ecm(n);
#else
    (void)edwards;
    ulong f = word56_ecm(n);
#endif
    if (f > 1 && f < n && n % f == 0) {
        W56_COUNT(ecm_hits);
        return f;
    }
    return 0;
}
#endif

static ulong split_composite(ulong n, int mode, unsigned *lower)
{
    W56_COUNT(split_calls);
    if (mode == 1) {
        W56_COUNT(squfof_calls);
        return n_factor_SQUFOF(n, 50000);
    }
#ifdef WORD56_BAND
#ifdef WORD56_MIX
    /* Changing only the local mode leaves the live-residual policy in
       place on both recursive children. */
    if (mode == 12) mode = n < edwards_threshold ? 8 : 10;
#endif
    if (mode == 7
#ifdef WORD56_EDW
        || mode == 10
#endif
    ) {
        ulong f = try_ecm(n, mode == 10);
        if (f) return f;
    } else if (mode >= 5) {
        if (*lower == BAND_NEXT_PRIME) {
            W56_COUNT(inherited_band_skips);
        } else {
            W56_COUNT(band_calls);
            ulong f = word56_band(n, mode == 6 || mode == 8 || mode == 13);
            if (f != 0) {
                if (f == 1 || f >= n || n % f) abort();
                W56_COUNT(band_hits);
                return f;
            }
            /* n is a known composite, and the band miss excludes all
               primes 151..8191. Every factor of n inherits the bound. */
            if (mode >= 8) *lower = BAND_NEXT_PRIME;
        }
#ifdef WORD56_MIX
        /* Both a fresh miss and an inherited bound exclude the full band. */
        if (mode == 13 && n >= edwards_threshold) {
            ulong f = try_ecm(n, 1);
            if (f) return f;
        }
#endif
    } else
#else
    (void)lower;
#endif
    if (mode >= 2) {
        ulong f = word56_ladder(n, mode - 2);
        if (f > 1 && f < n && n % f == 0)
            return f;
    }
    ulong f = 0;
    W56_COUNT(brent_calls);
    if (n_factor_pollard_brent_single(&f, n, 1, 2, 2048)) {
        W56_COUNT_IF(f > 1 && f < n && n % f == 0, brent_hits);
        return f;
    }
    return 0;
}

/* Every prime factor in this subtree is at least 151. This also ensures
   the odd, coprime-to-30 precondition of FLINT's no-trial primality path. */
static void finish_rough(n_factor_t *out, ulong n, unsigned copies, int mode, unsigned lower)
{
    if (n < (ulong)lower * lower || n_is_prime_odd_no_trial(n)) {
        n_factor_insert(out, n, copies);
        return;
    }
    if (n_is_square(n)) {
        finish_rough(out, n_sqrt(n), 2 * copies, mode, lower);
        return;
    }
    ulong f = split_composite(n, mode, &lower);
    if (f > 1 && f < n && n % f == 0) {
        W56_COUNT_IF(mode == 1, squfof_hits);
#ifdef WORD56_BAND
        /* A third prime factor with multiplicity would give n >= lower^3.
           This shortcut is enabled only after a certified band miss. */
        if (lower == BAND_NEXT_PRIME && n < (ulong)lower * lower * lower) {
            W56_COUNT(direct_prime_pairs);
            n_factor_insert(out, f, copies);
            n_factor_insert(out, n / f, copies);
            return;
        }
#endif
        finish_rough(out, f, copies, mode, lower);
        finish_rough(out, n / f, copies, mode, lower);
        return;
    }
    n_factor_t fallback;
    W56_COUNT(fallback_calls);
    n_factor(&fallback, n, 1);
    for (int i = 0; i < fallback.num; ++i)
        n_factor_insert(out, fallback.p[i], copies * fallback.exp[i]);
}

void front_factor(uint64_t input, n_factor_t *out, int mode)
{
    if (input == 0 || input >= (UINT64_C(1) << 56) || mode < 0 || mode > LAST_MODE)
        abort();
#ifdef WORD56_MIX
    if (mode == 11) mode = input < edwards_threshold ? 8 : 10;
#endif
    out->num = 0;
    unsigned twos = (unsigned)__builtin_ctzll(input);
    ulong n = input >> twos;
    if (twos)
        n_factor_insert(out, 2, twos);
    for (size_t i = 0; i < SMALL_COUNT; ++i) {
        ulong p = small_primes[i];
        if (n < p * p) {
            if (n != 1) n_factor_insert(out, n, 1);
            return;
        }
        ulong q = n * inverse[i];
        if (q <= largest_quotient[i]) {
            unsigned e = 0;
            do {
                n = q;
                q = n * inverse[i];
                ++e;
            } while (q <= largest_quotient[i]);
            n_factor_insert(out, p, e);
        }
    }
    if (n > 1)
        finish_rough(out, n, 1, mode, 151);
}
