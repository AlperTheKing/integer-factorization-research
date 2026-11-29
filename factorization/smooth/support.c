#include <gmp.h>
#include <limits.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

/* Single-threaded, positive inputs, exponents fitting uint16_t. */
_Static_assert(GMP_NUMB_BITS == 64 && GMP_NAIL_BITS == 0 && ULONG_MAX == UINT64_MAX,
               "the carry kernel needs 64-bit GMP limbs and unsigned long");
enum { COUNT = 168, LEVELS = 7 };
typedef struct {
    unsigned long power, inverse, limit;
    unsigned cap;
} Power;
static Power powers[LEVELS][COUNT];
static unsigned long primes[COUNT], inverse[COUNT], limits[COUNT];
static mpz_t quotient;

void support_init(void)
{
    unsigned char composite[998] = {0};
    int i = 0;
    for (unsigned long p = 2; p <= 997; ++p) {
        if (composite[p]) continue;
        for (unsigned long j = p * p; j <= 997; j += p) composite[j] = 1;
        primes[i] = p;
        if (p != 2) {
            unsigned long inv = 1;
            for (int j = 0; j < 6; ++j) inv *= 2 - p * inv;
            inverse[i] = inv;
            limits[i] = ULONG_MAX / p;
            for (unsigned j = 0; j < LEVELS; ++j) {
                Power *a = &powers[j][i];
                a->power = a->inverse = 1;
                a->cap = 0;
                while (a->cap < (1u << j) && a->power <= limits[i]) {
                    a->power *= p;
                    a->inverse *= inv;
                    ++a->cap;
                }
                a->limit = ULONG_MAX / a->power;
            }
        }
        ++i;
    }
    if (i != COUNT) abort();
    mpz_init(quotient);
}

void support_clear(void) { mpz_clear(quotient); }

/* M*Q = n + carry*2^(64*len). Per limb, q*M+c has low limb u
   and its high limb includes a single borrow precisely when u<c. */
static unsigned long make_quotient(mp_limb_t *out, const mp_limb_t *in,
                                   mp_size_t len, unsigned long m, unsigned long inv)
{
    unsigned long carry = 0;
    for (mp_size_t j = 0; j < len; ++j) {
        unsigned long u = in[j];
        unsigned long q = (u - carry) * inv;
        out[j] = q;
        carry = (unsigned long)(((__uint128_t)q * m) >> 64) + (u < carry);
    }
    return carry;
}

void support_factor(uint16_t exp[COUNT], mpz_t residual, const mpz_t input,
                    int inverse_mode)
{
    if (mpz_sgn(input) <= 0) abort();
    memset(exp, 0, COUNT * sizeof(*exp));
    mp_bitcnt_t twos = mpz_scan1(input, 0);
    if (twos > UINT16_MAX) abort();
    exp[0] = (uint16_t)twos;
    mpz_tdiv_q_2exp(residual, input, twos);
    unsigned char active[COUNT];
    unsigned total = COUNT - 1;
    for (unsigned i = 0; i < total; ++i) active[i] = (unsigned char)(i + 1);
    for (unsigned level = 0; total && mpz_cmp_ui(residual, 1); ) {
        const Power *row = powers[level];
        unsigned pos = 0, survivors = 0;
        while (pos < total && mpz_cmp_ui(residual, 1)) {
            unsigned start = pos;
            unsigned long m = 1, inv = 1;
            do {
                const Power *a = &row[active[pos++]];
                m *= a->power;
                inv *= a->inverse;
            } while (pos < total && m <= row[active[pos]].limit);
            mp_size_t len = (mp_size_t)mpz_size(residual);
            mp_limb_t *out = NULL;
            unsigned long sample;
            if (inverse_mode) {
                out = mpz_limbs_write(quotient, len);
                sample = make_quotient(out, mpz_limbs_read(residual), len, m, inv);
            } else {
                sample = mpz_fdiv_ui(residual, m);
            }
            unsigned long d = 1;
            for (unsigned j = start; j < pos; ++j) {
                unsigned i = active[j], v = 0;
                if (sample == 0) {
                    v = row[i].cap;
                } else {
                    unsigned long t = sample;
                    while (v < row[i].cap) {
                        unsigned long q = t * inverse[i];
                        if (q > limits[i]) break;
                        d *= primes[i];
                        ++v;
                        t = q;
                    }
                }
                if (v + exp[i] > UINT16_MAX) abort();
                exp[i] += (uint16_t)v;
                if (v == row[i].cap) active[survivors++] = (unsigned char)i;
            }
            if (sample == 0) d = m;
            if (inverse_mode) {
                if (d > 1) {
                    /* d divides both n and the terminal carry. Hence
                       Q*(m/d) mod 2^(64*len) equals the ordinary n/d. */
                    if (d != m) mpn_mul_1(out, out, len, m / d);
                    while (len && !out[len - 1]) --len;
                    mpz_limbs_finish(quotient, len);
                    mpz_swap(quotient, residual);
                } else {
                    mpz_limbs_finish(quotient, 0);
                }
            } else if (d > 1) {
                mpz_divexact_ui(residual, residual, d);
            }
        }
        total = survivors;
        if (level + 1 < LEVELS) ++level;
    }
}
