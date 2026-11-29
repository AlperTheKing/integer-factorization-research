#include "experiment.h"
#include <string.h>

/* Each cache entry stores the entire proved integer. A collision replaces
   evidence for an earlier input and cannot create a false hit. */
static Word proven[4096];
static const uint8_t bases[] = {2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37};

static uint64_t pow_word(uint64_t a, uint64_t e, uint64_t n)
{
    uint64_t x = 1;
    while (e) {
        if (e & 1) x = (uint64_t)((Word)x * a % n);
        e >>= 1;
        if (e) a = (uint64_t)((Word)a * a % n);
    }
    return x;
}

/* Called after excluding the first twelve primes as divisors. The least
   strong pseudoprime to these bases exceeds 2^64 (Sorenson and Webster,
   Math. Comp. 86, 2017, https://doi.org/10.1090/mcom/3134). */
static int prime_word(uint64_t n)
{
    unsigned s = (unsigned)__builtin_ctzll(n - 1);
    uint64_t d = (n - 1) >> s;
    for (size_t i = 0; i < sizeof(bases); ++i) {
        uint64_t x = pow_word(bases[i], d, n);
        if (x == 1 || x == n - 1) continue;
        for (unsigned j = 1; j < s && x != n - 1; ++j)
            x = (uint64_t)((Word)x * x % n);
        if (x != n - 1) return 0;
    }
    return 1;
}

static int verified_predecessor(Word n, const Factors *hints)
{
    if (!hints->count || hints->count > PRIME_SLOTS) return 0;
    Word remaining = n - 1;
    for (unsigned i = 0; i < hints->count; ++i) {
        Word q = hints->prime[i];
        if (q < 2 || q > remaining || !hints->exp[i]) return 0;
        for (unsigned j = 0; j < i; ++j)
            if (hints->prime[j] == q) return 0;
        for (unsigned k = 0; k < hints->exp[i]; ++k) {
            if (remaining % q) return 0;
            remaining /= q;
        }
        if (!prove_prime(q)) return 0;
    }
    return remaining == 1;
}

static int pocklington(Word n)
{
    mpz_t modulus, predecessor, a, exponent, value;
    mpz_inits(modulus, predecessor, a, exponent, value, NULL);
    word_to_mpz(modulus, n);
    mpz_sub_ui(predecessor, modulus, 1);
    Factors hints = {.count = 0};
    uint8_t witnessed[PRIME_SLOTS] = {0};
    unsigned needed = 0;
    int proved = 0;

    /* With n-1 fully factored, each q needs a witness for Fermat and
       gcd(a^((n-1)/q)-1,n)=1. For every prime p|n, these facts force
       n-1 | p-1 and thus p=n. Different q may use different witnesses. */
    for (unsigned base = 2; base <= 257; ++base) {
        mpz_set_ui(a, base);
        mpz_powm(value, a, predecessor, modulus);
        if (mpz_cmp_ui(value, 1)) break;
        if (base == 2) {
            back_factor(n - 1, &hints, 0);
            if (!verified_predecessor(n, &hints)) break;
            needed = hints.count;
        }
        for (unsigned i = 0; i < hints.count; ++i) {
            if (witnessed[i]) continue;
            word_to_mpz(exponent, (n - 1) / hints.prime[i]);
            mpz_powm(value, a, exponent, modulus);
            mpz_sub_ui(value, value, 1);
            mpz_gcd(value, value, modulus);
            if (mpz_cmp_ui(value, 1) == 0) {
                witnessed[i] = 1;
                --needed;
            } else if (mpz_cmp(value, modulus) != 0) {
                goto done;  /* A proper gcd is an explicit factor. */
            }
        }
        if (needed == 0) {
            proved = 1;
            break;
        }
    }
done:
    mpz_clears(modulus, predecessor, a, exponent, value, NULL);
    /* Exhaustion is a failure to certify. No probable-prime result is used
       in its place. Callers require 1 for every proposed prime factor. */
    return proved;
}

int prove_prime(Word n)
{
    if (n < 2 || n >= ((Word)1 << 104)) return 0;
    uint64_t key = (uint64_t)n ^ (uint64_t)(n >> 64);
    size_t slot = (key ^ (key >> 17)) & 4095u;
    if (proven[slot] == n) return 1;
    for (size_t i = 0; i < sizeof(bases); ++i) {
        if (n % bases[i] == 0) return n == bases[i];
    }
    int ok = n <= UINT64_MAX ? prime_word((uint64_t)n) : pocklington(n);
    if (ok) proven[slot] = n;
    return ok;
}

void proof_clear(void)
{
    memset(proven, 0, sizeof(proven));
}
