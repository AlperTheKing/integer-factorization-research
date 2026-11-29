/* Single-word order tests on odd residuals of the positive <=56-bit panel. */
#include <stdint.h>
#include <stdlib.h>
#include "profile.h"

typedef __uint128_t Wide;
typedef struct { uint64_t n, negative_inverse, one, two; } Mod;

static Mod modulus(uint64_t n)
{
    uint64_t x = n;
    for (int j = 0; j < 5; ++j) x *= 2 - n * x;
    uint64_t one = (UINT64_C(0) - n) % n;
    uint64_t two = one + one;
    return (Mod){n, -x, one, two < n ? two : two - n};
}

static inline uint64_t mul(Mod m, uint64_t a, uint64_t b)
{
    Wide t = (Wide)a * b;
    uint64_t q = (uint64_t)t * m.negative_inverse;
    /* t + q*n fits in 128 bits for n < 2^56. */
    uint64_t u = (uint64_t)((t + (Wide)q * m.n) >> 64);
    return u < m.n ? u : u - m.n;
}

static uint64_t subtract(Mod m, uint64_t a, uint64_t b)
{
    return a >= b ? a - b : a + m.n - b;
}

static uint64_t power(Mod m, uint64_t base, uint64_t exponent)
{
    uint64_t x = base;
    for (int i = 62 - __builtin_clzll(exponent); i >= 0; --i) {
        x = mul(m, x, x);
        if ((exponent >> i) & 1) x = mul(m, x, base);
    }
    return x;
}

static uint64_t power_wide(Mod m, uint64_t base, Wide exponent)
{
    uint64_t high = (uint64_t)(exponent >> 64);
    if (!high) return power(m, base, (uint64_t)exponent);
    uint64_t x = power(m, base, high);
    for (int i = 63; i >= 0; --i) {
        x = mul(m, x, x);
        if (((uint64_t)exponent >> i) & 1) x = mul(m, x, base);
    }
    return x;
}

/* If base = V_k(P) = z^k + z^(-k), these differential identities
   return V_(k*index)(P). All traces are Montgomery residues. */
static uint64_t lucas(Mod m, uint64_t base, uint64_t index)
{
    uint64_t a = base, b = subtract(m, mul(m, base, base), m.two);
    for (int i = 62 - __builtin_clzll(index); i >= 0; --i) {
        uint64_t mid = subtract(m, mul(m, a, b), base);
        if ((index >> i) & 1) {
            b = subtract(m, mul(m, b, b), m.two);
            a = mid;
        } else {
            a = subtract(m, mul(m, a, a), m.two);
            b = mid;
        }
    }
    return a;
}

static uint64_t gcd_word(uint64_t a, uint64_t b)
{
    while (b) {
        uint64_t r = a % b;
        a = b;
        b = r;
    }
    return a;
}

/* Saturation means 2^E = 1 modulo n. Keep all other primary parts of
   E and omit the entire l-part, then add back l's individually. For
   squarefree n, some proper gcd exists here iff the orders of 2 at the
   prime divisors of n are not all equal. */
static uint64_t recover_orders(Mod m, Wide exponent, unsigned bound)
{
    static const unsigned char primes[] = {2,3,5,7,11,13,17,19,23,29,31,37,41,43,47};
    for (unsigned k = 0; k < sizeof(primes) && primes[k] <= bound; ++k) {
        unsigned p = primes[k], pp = p;
        while (pp <= bound / p) pp *= p;
        uint64_t x = power_wide(m, m.two, exponent / pp);
        for (;;) {
            uint64_t d = gcd_word(subtract(m, x, m.one), m.n);
            if (d > 1 && d < m.n) {
                W56_COUNT(recovery_hits);
                return d;
            }
            if (d == m.n || pp == p) break;
            pp /= p;
            x = power(m, x, p);
        }
    }
    return 0;
}

uint64_t word56_ladder(uint64_t n, int variant)
{
    if (n < 3 || !(n & 1) || n >= (UINT64_C(1) << 56) ||
        variant < 0 || variant > 2) abort();
    W56_COUNT_IF(variant != 2, scalar_attempts);
    W56_COUNT_IF(variant == 2, lucas_attempts);
    /* Successive ratios of lcm(1,...,B), for B = 7, 19 and 47. */
    static const uint64_t ratios[] = {420, 554268, UINT64_C(1901781755670)};
    static const unsigned bounds[] = {7,19,47};
    Mod m = modulus(n);
    uint64_t x = m.two;
    if (variant == 2) {
        x = m.two + m.one; /* P = 3, discriminant 5. */
        if (x >= n) x -= n;
    }
    Wide exponent = 1;
    for (unsigned j = 0; j < 3; ++j) {
        x = variant == 2 ? lucas(m, x, ratios[j]) : power(m, x, ratios[j]);
        uint64_t d = gcd_word(subtract(m, x, variant == 2 ? m.two : m.one), n);
        if (d > 1 && d < n) {
            W56_COUNT(ordinary_hits);
            return d;
        }
        if (variant == 1) exponent *= ratios[j];
        W56_COUNT_IF(d == n, saturations);
        if (d == n) return variant == 1 ? recover_orders(m, exponent, bounds[j]) : 0;
    }
    return 0;
}
