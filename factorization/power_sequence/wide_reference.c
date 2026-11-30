/* Native FLINT rho/ECM and a complete resident GMP primorial control. */
#include <stdint.h>
#include <stdlib.h>
#include <pthread.h>
#include <gmp.h>
#include <flint/fmpz.h>
#include <flint/fmpz_factor.h>
#include <flint/ulong_extras.h>

#ifndef WIDE_TRIAL_BITS
#define WIDE_TRIAL_BITS 28
#endif
_Static_assert(WIDE_TRIAL_BITS >= 8 && WIDE_TRIAL_BITS <= 28, "unsupported trial limit");
enum { LEVELS = 6 };
static const unsigned long prime_bound = (1UL << WIDE_TRIAL_BITS) - 1;
static const unsigned levels[LEVELS] = {8, 12, 16, 20, 24, 28};
static pthread_once_t sieve_once = PTHREAD_ONCE_INIT;
static pthread_once_t seed_once = PTHREAD_ONCE_INIT;
static mpz_t prefixes[LEVELS];
static unsigned count;
static unsigned long rotation_seed = 317161;

static void initialize_seed(void)
{
    const char *text = getenv("PROBE_ROTATION_SEED");
    if (text) rotation_seed = strtoul(text, NULL, 10);
}

static void initialize_primorials(void)
{
    for (unsigned i = 0; i < LEVELS; ++i) {
        unsigned long end = 1UL << levels[i];
        if (end > prime_bound) end = prime_bound;
        mpz_init(prefixes[count]);
        mpz_primorial_ui(prefixes[count], end);
        ++count;
        if (end == prime_bound) break;
    }
}

int pp_hidden_init_mode(unsigned mode)
{
    if (mode > 2) return -1;
    if (mode == 2) return pthread_once(&sieve_once, initialize_primorials) == 0 ? 1 : -1;
    return pthread_once(&seed_once, initialize_seed) == 0 ? 1 : -1;
}

/* Total significant GMP limb bytes for the resident primorials. Call after setup. */
size_t pp_trial_storage(void)
{
    size_t bytes = 0;
    for (unsigned i = 0; i < count; ++i)
        bytes += mpz_size(prefixes[i]) * sizeof(mp_limb_t);
    return bytes;
}

unsigned long pp_trial_limit(void)
{
    return prime_bound;
}

static unsigned long smallest_prime(mpz_srcptr squarefree_gcd)
{
    if (mpz_cmp_ui(squarefree_gcd, prime_bound) <= 0) {
        unsigned long p = mpz_get_ui(squarefree_gcd);
        if (n_is_prime(p)) return p;
    }
    fmpz_t n;
    fmpz_init(n);
    fmpz_set_mpz(n, squarefree_gcd);
    fmpz_factor_t factors;
    fmpz_factor_init(factors);
    fmpz_factor(factors, n);
    unsigned long smallest = 0;
    for (slong i = 0; i < factors->num; ++i) {
        unsigned long p = fmpz_get_ui(factors->p + i);
        if (smallest == 0 || p < smallest) smallest = p;
    }
    fmpz_factor_clear(factors);
    fmpz_clear(n);
    return smallest;
}

static int bounded_prime(mpz_ptr out, mpz_srcptr n)
{
    if (pthread_once(&sieve_once, initialize_primorials) != 0) return -1;
    mpz_t g;
    mpz_init(g);
    int found = 0;
    for (unsigned i = 0; i < count; ++i) {
        mpz_gcd(g, n, prefixes[i]);
        if (mpz_cmp_ui(g, 1) > 0) {
            unsigned long p = smallest_prime(g);
            if (p < 2 || p > prime_bound || !mpz_divisible_ui_p(n, p)) {
                found = -1;
            } else if (mpz_cmp_ui(n, p) > 0) {
                mpz_set_ui(out, p);
                found = 1;
            }
            break;
        }
    }
    mpz_clear(g);
    return found;
}

int pp_hidden(mpz_ptr out, mpz_srcptr n, unsigned mode)
{
    if (!out || !n || mode > 2) return -1;
    if (mpz_cmp_ui(n, 3) <= 0) return 0;
    if (mpz_even_p(n)) {
        mpz_set_ui(out, 2);
        return 1;
    }
    if (mode == 2) return bounded_prime(out, n);
    if (pthread_once(&seed_once, initialize_seed) != 0) return -1;
    fmpz_t operand, divisor;
    fmpz_init(operand);
    fmpz_init(divisor);
    fmpz_set_mpz(operand, n);
    flint_rand_t rng;
    flint_rand_init(rng);
    flint_rand_set_seed(rng, rotation_seed, mpz_get_ui(n));
    int code = mode == 0 ? fmpz_factor_pollard_brent(divisor, rng, operand, 2, 8192)
                         : fmpz_factor_ecm(divisor, 8, 100, 1500, rng, operand);
    int found = code && fmpz_cmp_ui(divisor, 1) > 0 && fmpz_cmp(divisor, operand) < 0;
    if (found) fmpz_get_mpz(out, divisor);
    flint_rand_clear(rng);
    fmpz_clear(divisor);
    fmpz_clear(operand);
    return found;
}
