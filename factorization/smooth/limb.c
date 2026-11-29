/* Extract all valuations at primes <=997. Positive inputs only. The output
   exponent type limits each valuation to UINT16_MAX. Single-threaded setup. */
#include <gmp.h>
#include <limits.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#if GMP_NUMB_BITS != 64 || ULONG_MAX != UINT64_MAX
#error "This experiment uses 64-bit GMP limbs without nails and 64-bit unsigned long."
#endif

enum { bound = 997, prime_count = 168, fast_limbs = 64 };
static const uint64_t modulus_limit = (UINT64_C(1) << 57) - 1;

struct modulus {
    uint64_t value;
    uint64_t negative_inverse;
    uint64_t weight[fast_limbs];
};

struct prime {
    uint64_t value, inverse, quotient_limit;
    unsigned max_exponent;
    mpz_t big;
    struct modulus high_power;
};

struct block {
    unsigned begin, end;
    struct modulus squares;
};

static struct prime primes[prime_count];
/* Any two odd prime squares through 997 fit below 2^57. */
static struct block blocks[prime_count / 2];
static unsigned block_count;
static int initialized;

static uint64_t inverse_odd(uint64_t n)
{
    uint64_t inv = n;
    for (unsigned i = 0; i < 5; ++i)
        inv *= 2 - inv * n;
    return inv;
}

static void prepare_modulus(struct modulus *m, uint64_t value)
{
    m->value = value;
    m->negative_inverse = -inverse_odd(value);
    m->weight[0] = 1;
    for (unsigned j = 1; j < fast_limbs; ++j)
        m->weight[j] = (uint64_t)(((__uint128_t)m->weight[j - 1] << 64) % value);
}

void limb_init(void)
{
    if (initialized) return;
    unsigned char composite[bound + 1] = {0};
    unsigned count = 0;
    for (unsigned n = 2; n <= bound; ++n) {
        if (composite[n]) continue;
        if (count >= prime_count) abort();
        struct prime *p = &primes[count++];
        p->value = n;
        mpz_init_set_ui(p->big, n);
        if (n != 2) {
            p->inverse = inverse_odd(n);
            p->quotient_limit = UINT64_MAX / n;
            uint64_t power = n;
            p->max_exponent = 1;
            while (power <= modulus_limit / n) {
                power *= n;
                ++p->max_exponent;
            }
            prepare_modulus(&p->high_power, power);
        }
        for (unsigned m = n * n; m <= bound; m += n)
            composite[m] = 1;
    }
    if (count != prime_count) abort();
    block_count = 0;
    for (unsigned i = 1; i < prime_count;) {
        struct block *b = &blocks[block_count++];
        b->begin = i;
        uint64_t product = 1;
        while (i < prime_count) {
            uint64_t square = primes[i].value * primes[i].value;
            if (product > modulus_limit / square) break;
            product *= square;
            ++i;
        }
        b->end = i;
        prepare_modulus(&b->squares, product);
    }
    initialized = 1;
}

void limb_clear(void)
{
    if (!initialized) return;
    for (unsigned i = 0; i < prime_count; ++i)
        mpz_clear(primes[i].big);
    initialized = 0;
}

/* Return a word having the same truncated valuations as n at all primes
   dividing M. If B=2^64 and S=sum(n[j]*(B^j mod M)), then S=n mod M.
   For at most 64 limbs and M<2^57 we have S<2^127. The Montgomery lift
   (S+u*M)/B is integral with u=-S/M mod B, and fits in 64 bits.
   Since B is coprime to M, it preserves divisibility by all divisors of M. */
static inline uint64_t valuation_word(const mpz_t n, const struct modulus *m)
{
    size_t len = mpz_size(n);
    const mp_limb_t *words = mpz_limbs_read(n);
    if (len == 1) return words[0];
    if (len > fast_limbs) return mpz_fdiv_ui(n, m->value);
    __uint128_t sum = words[0];
    for (size_t j = 1; j < len; ++j)
        sum += (__uint128_t)words[j] * m->weight[j];
    uint64_t lo = (uint64_t)sum;
    uint64_t u = lo * m->negative_inverse;
    return (uint64_t)(sum >> 64) + (uint64_t)((__uint128_t)u * m->value >> 64)
           + (lo != 0);
}

static inline void store_exponent(uint16_t *out, mp_bitcnt_t e)
{
    if (e > UINT16_MAX) abort();
    *out = (uint16_t)e;
}

static inline void accumulate_divisor(mpz_t n, uint64_t *pending, uint64_t divisor)
{
    __uint128_t product = (__uint128_t)*pending * divisor;
    if (product > UINT64_MAX) {
        mpz_divexact_ui(n, n, *pending);
        *pending = divisor;
    } else {
        *pending = (uint64_t)product;
    }
}

void limb_factor(uint16_t exp[168], mpz_t residual, const mpz_t input)
{
    if (!initialized || mpz_sgn(input) <= 0) abort();
    memset(exp, 0, prime_count * sizeof(*exp));
    mp_bitcnt_t twos = mpz_scan1(input, 0);
    store_exponent(&exp[0], twos);
    mpz_tdiv_q_2exp(residual, input, twos);
    uint64_t pending = 1;
    for (unsigned k = 0; k < block_count && mpz_cmp_ui(residual, pending) != 0; ++k) {
        const struct block *b = &blocks[k];
        uint64_t r = valuation_word(residual, &b->squares);
        for (unsigned i = b->begin; i < b->end; ++i) {
            const struct prime *p = &primes[i];
            uint64_t q = r * p->inverse;
            if (q > p->quotient_limit) continue;
            if (q * p->inverse > p->quotient_limit) {
                exp[i] = 1;
                accumulate_divisor(residual, &pending, p->value);
                continue;
            }
            /* The square-block modulus proves p^2|n. Extract higher
               valuations from a new scaled residue modulo p^k. */
            uint64_t v = valuation_word(residual, &p->high_power);
            v = v * p->inverse * p->inverse;
            unsigned e = 2;
            uint64_t power = p->value * p->value;
            while (e < p->max_exponent) {
                q = v * p->inverse;
                if (q > p->quotient_limit) break;
                v = q;
                power *= p->value;
                ++e;
            }
            if (e == p->max_exponent) {
                store_exponent(&exp[i], mpz_remove(residual, residual, p->big));
            } else {
                exp[i] = (uint16_t)e;
                accumulate_divisor(residual, &pending, power);
            }
        }
    }
    if (pending != 1)
        mpz_divexact_ui(residual, residual, pending);
}
