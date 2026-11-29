#include "tree.h"

#include <limits.h>
#include <stdlib.h>
#include <string.h>

enum { PBOUND = 997, NPRIMES = 168,
       LEAVES = sizeof(unsigned long) >= 8 ? 32 : 64,
       DEPTH = sizeof(unsigned long) >= 8 ? 6 : 7 };

struct leaf {
    unsigned first, end;
    unsigned long modulus;
};

static struct leaf leaves[LEAVES];
static unsigned long primes[NPRIMES], inverses[NPRIMES], limits[NPRIMES];
static unsigned prime_index[PBOUND + 1];
static mpz_t products[2 * LEAVES], reductions[DEPTH], g, next_g, finished, word_prime;
static unsigned leaf_count;
static int initialized;

void tree_init(void)
{
    if (initialized)
        return;
    unsigned char composite[PBOUND + 1] = {0};
    unsigned count = 0;
    for (unsigned p = 2; p <= PBOUND; ++p) {
        if (composite[p]) continue;
        if (count == NPRIMES) abort();
        prime_index[p] = count;
        primes[count] = p;
        unsigned long x = 1;
        if (p != 2) {
            for (unsigned bits = 1; bits < sizeof(x) * CHAR_BIT; bits *= 2)
                x *= 2UL - p * x;
            inverses[count] = x;
            limits[count] = ULONG_MAX / p;
        }
        ++count;
        for (unsigned j = p * p; j <= PBOUND; j += p)
            composite[j] = 1;
    }
    if (count != NPRIMES) abort();
    for (unsigned i = 1; i < 2 * LEAVES; ++i)
        mpz_init_set_ui(products[i], 1);
    for (unsigned i = 1; i < NPRIMES;) {
        if (leaf_count == LEAVES) abort();
        struct leaf *b = &leaves[leaf_count];
        b->first = i;
        b->modulus = 1;
        do {
            b->modulus *= primes[i++];
        } while (i < NPRIMES && b->modulus <= ULONG_MAX / primes[i]);
        b->end = i;
        mpz_set_ui(products[LEAVES + leaf_count], b->modulus);
        ++leaf_count;
    }
    for (unsigned i = LEAVES - 1; i; --i)
        mpz_mul(products[i], products[2*i], products[2*i+1]);
    for (unsigned i = 0; i < DEPTH; ++i) mpz_init(reductions[i]);
    mpz_inits(g, next_g, finished, word_prime, NULL);
    initialized = 1;
}

void tree_clear(void)
{
    if (!initialized) return;
    for (unsigned i = 1; i < 2 * LEAVES; ++i) mpz_clear(products[i]);
    for (unsigned i = 0; i < DEPTH; ++i) mpz_clear(reductions[i]);
    mpz_clears(g, next_g, finished, word_prime, NULL);
    leaf_count = 0;
    initialized = 0;
}

static size_t limb_bytes(mpz_srcptr v)
{
    return (size_t)v->_mp_alloc * sizeof(mp_limb_t);
}

size_t tree_owned_bytes(void)
{
    size_t b = sizeof(leaves) + sizeof(primes) + sizeof(inverses) + sizeof(limits)
             + sizeof(prime_index) + sizeof(products) + sizeof(reductions)
             + sizeof(g) + sizeof(next_g) + sizeof(finished) + sizeof(word_prime)
             + sizeof(leaf_count) + sizeof(initialized);
    if (!initialized) return b;
    for (unsigned i = 1; i < 2 * LEAVES; ++i) b += limb_bytes(products[i]);
    for (unsigned i = 0; i < DEPTH; ++i) b += limb_bytes(reductions[i]);
    return b + limb_bytes(g) + limb_bytes(next_g) + limb_bytes(finished) + limb_bytes(word_prime);
}

/* value is the product of distinct table primes. If residual is non-NULL
   the active primes can have additional copies in residual; remove those too. */
static void label_small(unsigned long value, unsigned long offset, uint16_t *out,
                        mpz_ptr residual)
{
    for (unsigned i = 1; value > 1; ++i) {
        if (value <= PBOUND && prime_index[value] != 0) i = prime_index[value];
        unsigned long q = value * inverses[i];
        if (q > limits[i]) continue;
        unsigned long exponent = offset;
        if (residual) {
            mpz_set_ui(word_prime, primes[i]);
            mp_bitcnt_t extra = mpz_remove(residual, residual, word_prime);
            if (extra > UINT16_MAX - offset) abort();
            exponent += extra;
        }
        out[i] = (uint16_t)exponent;
        value = q;
    }
}

static void label_tree(unsigned node, unsigned depth, mpz_srcptr x,
                       unsigned long exponent, uint16_t *out)
{
    if (node >= LEAVES) {
        unsigned leaf = node - LEAVES;
        if (leaf >= leaf_count) return;
        const struct leaf *b = &leaves[leaf];
        unsigned long r = mpz_size(x) <= 1 ? mpz_get_ui(x) : mpz_fdiv_ui(x, b->modulus);
        for (unsigned i = b->first; i < b->end; ++i)
            if (r * inverses[i] <= limits[i]) out[i] = (uint16_t)exponent;
        return;
    }
    if (mpz_cmp_ui(products[node], 1) == 0) return;
    if (mpz_cmp(x, products[node]) >= 0) {
        mpz_mod(reductions[depth], x, products[node]);
        x = reductions[depth];
    }
    if (mpz_cmp_ui(x, 1) == 0) return;
    label_tree(2 * node, depth + 1, x, exponent, out);
    label_tree(2 * node + 1, depth + 1, x, exponent, out);
}

void tree_factor(uint16_t out[NPRIMES], mpz_t residual, const mpz_t input)
{
    if (!initialized || mpz_sgn(input) <= 0) abort();
    memset(out, 0, NPRIMES * sizeof(*out));
    mp_bitcnt_t twos = mpz_scan1(input, 0);
    if (twos > UINT16_MAX) abort();
    out[0] = (uint16_t)twos;
    mpz_tdiv_q_2exp(residual, input, twos);
    mpz_gcd(g, residual, products[1]);
    unsigned long offset = 0;
    while (mpz_cmp_ui(g, 1) > 0) {
        if (mpz_fits_ulong_p(g)) {
            label_small(mpz_get_ui(g), offset, out, residual);
            return;
        }
        /* g is squarefree and contains exactly the active odd primes.
           Its multiplicity is the minimum remaining exponent on this support. */
        mp_bitcnt_t step = mpz_remove(residual, residual, g);
        if (step == 0 || step > UINT16_MAX - offset) abort();
        offset += step;
        if (mpz_cmp_ui(residual, 1) == 0) mpz_set_ui(next_g, 1);
        else mpz_gcd(next_g, residual, g);
        if (mpz_cmp_ui(next_g, 1) == 0) mpz_swap(finished, g);
        else mpz_divexact(finished, g, next_g);
        if (mpz_fits_ulong_p(finished))
            label_small(mpz_get_ui(finished), offset, out, NULL);
        else
            label_tree(1, 0, finished, offset, out);
        mpz_swap(g, next_g);
    }
}
