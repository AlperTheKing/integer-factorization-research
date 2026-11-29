/* Build with batch.c -DBATCH104_CHECK_TREE -lgmp. Only finish() is
   replaced; the production code builds and descends every tree. */
#include <stdio.h>
#include <limits.h>
#include "experiment.h"

_Static_assert(ULONG_MAX == UINT64_MAX, "the independent oracle uses 64-bit unsigned long");
void batch_check_numerator(mpz_srcptr x);
extern size_t batch_check_wraps;

enum { MAX_LEAVES = 257 };
static Factors unused_outputs[MAX_LEAVES];
static const Word *inputs;
static size_t next, length, cases, leaves[3];
static unsigned current_mode;
static mpz_t numerator, modulus, wanted;

/* Separate from the benchmark's word-import helper. */
static void from_word(mpz_ptr z, Word n)
{
    mpz_set_ui(z, (unsigned long)(n >> 64));
    mpz_mul_2exp(z, z, 64);
    mpz_add_ui(z, z, (unsigned long)n);
}

void batch_check_leaf(Word n, mpz_srcptr r)
{
    if (next >= length || n != inputs[next]) abort();
    from_word(modulus, n);
    mpz_mod(wanted, numerator, modulus);
    if (mpz_cmp(r, wanted)) {
        gmp_fprintf(stderr, "case %zu mode %u leaf %zu modulus %Zd expected %Zd got %Zd\n",
                    cases, current_mode, next, modulus, wanted, r);
        abort();
    }
    ++next;
}

static void compare(const Word *in, size_t n)
{
    if (n > MAX_LEAVES) abort();
    inputs = in;
    length = n;
    for (current_mode = 1; current_mode <= 2; ++current_mode) {
        next = 0;
        batch_factor(in, unused_outputs, n, (int)current_mode, 0);
        if (next != n) abort();
        leaves[current_mode] += next;
    }
    ++cases;
}

static uint64_t random_word(uint64_t *state)
{
    uint64_t x = (*state += UINT64_C(0x9e3779b97f4a7c15));
    x = (x ^ (x >> 30)) * UINT64_C(0xbf58476d1ce4e5b9);
    x = (x ^ (x >> 27)) * UINT64_C(0x94d049bb133111eb);
    return x ^ (x >> 31);
}

static void set_and_compare(const Word *in, size_t n)
{
    batch_check_numerator(numerator);
    compare(in, n);
}

int main(void)
{
    batch_init();
    mpz_inits(numerator, modulus, wanted, NULL);

    /* First check the actual initialized primorial with no substitution. */
    mpz_primorial_ui(numerator, SMALL_BOUND);
    Word in[MAX_LEAVES];
    const Word top = (Word)1 << 103;
    const Word edge[] = {1, 2, 3, 6, 30, 65521, (Word)1 << 64,
                         UINT64_MAX, ((Word)1 << 64) + 1, top - 1,
                         top, top + 1, top + (top - 1)};
    const size_t edges = sizeof(edge) / sizeof(*edge);
    uint64_t state = UINT64_C(0x511453a41ab765e9);
    for (size_t i = 0; i < MAX_LEAVES; ++i) {
        uint64_t hi = random_word(&state), lo = random_word(&state);
        Word common = ((Word)(hi & ((UINT64_C(1) << 37) - 1)) << 64) | lo;
        in[i] = (i % 3) ? edge[i % edges] : 6 * (common | 1);
    }
    for (size_t n = 0; n <= MAX_LEAVES; ++n) compare(in, n);
    size_t primorial_leaves = leaves[1];

    /* On each ordered pair, check every numerator in one full period,
       including both representations of zero at the root. */
    for (unsigned a = 1; a <= 15; ++a) {
        for (unsigned b = 1; b <= 15; ++b) {
            Word pair[2] = {a, b};
            for (unsigned k = 0; k <= a*b; ++k) {
                mpz_set_ui(numerator, k);
                set_and_compare(pair, 2);
            }
        }
    }

    /* Force the nonzero approximation just below a zero residue. The
       scaled leaf first rounds to 3 and must wrap this value back to zero. */
    Word wrap_pair[] = {3, 5};
    size_t before = batch_check_wraps;
    mpz_set_ui(numerator, 3);
    set_and_compare(wrap_pair, 2);
    if (batch_check_wraps <= before) abort();

    mpz_t period, midpoint, word;
    mpz_inits(period, midpoint, word, NULL);
    const unsigned widths[] = {1, 2, 3, 7, 15, 16, 31, 63, 64, 65, 127, 128, 129, 255, 256, 257};
    for (size_t j = 0; j < sizeof(widths)/sizeof(*widths); ++j) {
        unsigned n = widths[j];
        mpz_set_ui(period, 1);
        for (unsigned i = 0; i < n; ++i) {
            from_word(word, in[i]);
            mpz_mul(period, period, word);
        }
        mpz_fdiv_q_2exp(midpoint, period, 1);
        /* Sweep immediate neighbors of integer and half-integer multiples
           of the complete product, including padded and multi-tile cases. */
        for (unsigned k = 0; k <= 3; ++k) {
            for (unsigned half = 0; half <= 1; ++half) {
                for (int delta = -1; delta <= 1; ++delta) {
                    mpz_mul_ui(numerator, period, k);
                    if (half) mpz_add(numerator, numerator, midpoint);
                    if (delta < 0) {
                        if (mpz_sgn(numerator) == 0) continue;
                        mpz_sub_ui(numerator, numerator, 1);
                    } else {
                        mpz_add_ui(numerator, numerator, (unsigned)delta);
                    }
                    set_and_compare(in, n);
                }
            }
        }
    }
    printf("cases=%zu primorial_leaves_per_mode=%zu ordinary_leaves=%zu "
           "scaled_leaves=%zu verified_zero_wraps=%zu\n",
           cases, primorial_leaves, leaves[1], leaves[2], batch_check_wraps);
    mpz_clears(numerator, modulus, wanted, period, midpoint, word, NULL);
    batch_clear();
    return 0;
}
