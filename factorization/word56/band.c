/* Same fixed trial band processed either prime by prime or with one GCD. */
#include <flint/ulong_extras.h>
#include <gmp.h>
#include <limits.h>
#include <stdint.h>
#include <stdlib.h>

_Static_assert(GMP_NUMB_BITS == 64 && ULONG_MAX == UINT64_MAX,
               "word56 band requires 64-bit GMP words and unsigned long");

enum { FIRST_PRIME = 151, LAST_PRIME = 8191, COUNT = 993 };
static uint16_t primes[COUNT];
static unsigned long inverse[COUNT], largest_quotient[COUNT];
static mpz_t prime_product;

void band_init(void)
{
    unsigned char composite[LAST_PRIME + 1] = {0};
    unsigned count = 0;
    unsigned long chunk = 1;
    mpz_init2(prime_product, 11445);
    mpz_set_ui(prime_product, 1);
    for (unsigned p = 2; p <= LAST_PRIME; ++p) {
        if (composite[p]) continue;
        for (unsigned j = p * p; j <= LAST_PRIME; j += p)
            composite[j] = 1;
        if (p < FIRST_PRIME) continue;
        if (count == COUNT) abort();
        unsigned long x = 1;
        for (int i = 0; i < 6; ++i) x *= 2 - p * x;
        primes[count] = (uint16_t)p;
        inverse[count] = x;
        largest_quotient[count] = ULONG_MAX / p;
        if (chunk > largest_quotient[count]) {
            mpz_mul_ui(prime_product, prime_product, chunk);
            chunk = 1;
        }
        chunk *= p;
        ++count;
    }
    if (count != COUNT) abort();
    mpz_mul_ui(prime_product, prime_product, chunk);
}

size_t band_bytes(void)
{
    return sizeof(primes) + sizeof(inverse) + sizeof(largest_quotient) +
           sizeof(prime_product) + sizeof(mp_limb_t) * (size_t)prime_product->_mp_alloc;
}

void band_clear(void)
{
    mpz_clear(prime_product);
}

static uint64_t scalar_band(uint64_t n)
{
    for (unsigned i = 0; i < COUNT; ++i) {
        if (n * inverse[i] <= largest_quotient[i] && n != primes[i])
            return primes[i];
    }
    return 0;
}

uint64_t word56_band(uint64_t n, int product)
{
    if (n < 3 || !(n & 1) || n >= (UINT64_C(1) << 56)) abort();
    if (!product) return scalar_band(n);
    mp_limb_t r = mpn_mod_1(mpz_limbs_read(prime_product), (mp_size_t)mpz_size(prime_product), n);
    uint64_t g = n_gcd(n, r);
    if (g == n) return scalar_band(n);
    return g == 1 ? 0 : g;
}
