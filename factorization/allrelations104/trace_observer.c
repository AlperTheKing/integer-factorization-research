/* Link to the original adic104 observer objects. No kernel code changes. */
#include "oracle.h"
#include "kmpqs.h"
#include <inttypes.h>
#include <limits.h>
#include <stdlib.h>

_Static_assert(LONG_MAX == INT64_MAX, "LP64 required");
unsigned lp_policy = 1, lp_observed;
static unsigned ordinal;

void oracle_scores(const uint8_t *scores, unsigned length)
{
    (void)scores;
    (void)length;
}

void oracle_poly(mpz_t n, unsigned k, unsigned pmax, int64_t a, int64_t b,
                 uint64_t native_c, unsigned length, unsigned disp,
                 struct oracle_prime *fb, unsigned count, unsigned ordinary,
                 uint16_t **survivors, unsigned ev)
{
    mpz_t c, kn, low;
    mpz_inits(c, kn, low, NULL);
    mpz_mul_ui(kn, n, k);
    mpz_set_si(c, b);
    mpz_mul(c, c, c);
    mpz_sub(c, c, kn);
    if (a <= 0 || !mpz_divisible_ui_p(c, a)) abort();
    mpz_divexact_ui(c, c, a);
    mpz_fdiv_r_2exp(low, c, 64);
    if (mpz_get_ui(low) != native_c) abort();

    printf("P %u %u %" PRId64 " %" PRId64 " %u %u %u", length, disp, a, b, k, ev, pmax);
    for (unsigned j = 0; j < count; ++j) printf(" %u", fb[j].p);
    gmp_printf("\nD %u %Zd %u\nS", ++ordinal, c, ordinary);
    for (unsigned j = 0; j < ev; ++j) {
        unsigned position = survivors[j][0];
        if (position >= length) abort();
        printf(" %u", position);
    }
    putchar('\n');
    mpz_clears(c, kn, low, NULL);
}

void *kmpqs1_ctx_new(void);
void *kmpqs3_ctx_new(void);
int kmpqs1_run(void *, mpz_t, size_t, mpz_t **);
int kmpqs3_run(void *, mpz_t, size_t, mpz_t **);
void kmpqs1_ctx_free(void *);
void kmpqs3_ctx_free(void *);

int main(void)
{
    void *small = kmpqs1_ctx_new(), *large = kmpqs3_ctx_new();
    mpz_t n, product;
    mpz_inits(n, product, NULL);
    char line[256], hex[32];
    if (!fgets(line, sizeof(line), stdin)) return 1;
    while (fgets(line, sizeof(line), stdin)) {
        unsigned seed, id, bits;
        if (sscanf(line, "%u %u %u %31s", &seed, &id, &bits, hex) != 4 ||
            mpz_set_str(n, hex, 16) || bits < 72 || bits > 104 || mpz_sizeinbase(n, 2) != bits)
            abort();
        printf("I %u %u %u %s\n", seed, id, bits, hex);
        ordinal = 0;
        mpz_t *factors = NULL;
        int found = bits <= KMPQS1_MAX_BITS ? kmpqs1_run(small, n, 104, &factors)
                                            : kmpqs3_run(large, n, 104, &factors);
        if (found != 2 || !factors) abort();
        mpz_mul(product, factors[0], factors[1]);
        if (mpz_cmp(product, n) || mpz_cmp_ui(factors[0], 1) <= 0 ||
            mpz_cmp_ui(factors[1], 1) <= 0) abort();
        unsigned hi = mpz_cmp(factors[0], factors[1]) > 0 ? 0 : 1;
        gmp_printf("Z 2 %Zx %Zx\n", factors[1-hi], factors[hi]);
    }
    kmpqs1_ctx_free(small);
    kmpqs3_ctx_free(large);
    mpz_clears(n, product, NULL);
    return ferror(stdin) || fflush(stdout);
}
