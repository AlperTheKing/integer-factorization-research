#include "experiment.h"
#include "kmpqs.h"

/* Single-threaded benchmark; KMPQS owns all its returned mpz_t values. */
static kmpqs_ctx_t *context;

void qs_init(void)
{
    if (context) return;
    context = kmpqs_ctx_new();
    if (!context) abort();
    /* The public API creates each sieve context on first use. Warm both
       on fixed rough composites outside the steady-state timings. */
    Word warm = (((Word)1 << 61) - 1) * 65537;
    mpz_t input, *factors;
    mpz_init(input);
    word_to_mpz(input, warm);
    (void)kmpqs_factor_ctx(context, input, 104, &factors);
    word_to_mpz(input, warm * 67108859);
    (void)kmpqs_factor_ctx(context, input, 104, &factors);
    mpz_clear(input);
}

void qs_clear(void)
{
    kmpqs_ctx_free(context);
    context = NULL;
}

/* The input has been proved composite, with every prime divisor >=65537.
   A nonzero return gives a copied proper partition, not primality evidence. */
unsigned qs_parts(Word n, Word parts[PRIME_SLOTS])
{
    if (!n || n >> 104 || !context) abort();
    if (n < (Word)65537 * 65537 || !(n & 1)) return 0;
    mpz_t input;
    mpz_init(input);
    word_to_mpz(input, n);
    unsigned count = 0;
    if (mpz_perfect_power_p(input)) {
        /* 65537^7 exceeds the input range. Select the largest exact
           exponent so that prime powers are split completely in one call. */
        mpz_t root;
        mpz_init(root);
        for (unsigned e = 6; e >= 2; --e) {
            if (!mpz_root(root, input, e)) continue;
            Word base = word_from_mpz(root);
            for (unsigned i = 0; i < e; ++i) parts[i] = base;
            count = e;
            break;
        }
        mpz_clear(root);
    } else {
        mpz_t *factors = NULL;
        int found = kmpqs_factor_ctx(context, input, 104, &factors);
        if (found >= 2 && found <= PRIME_SLOTS && factors) {
            count = (unsigned)found;
            for (unsigned i = 0; i < count; ++i) {
                if (mpz_cmp_ui(factors[i], 1) <= 0 || mpz_cmp(factors[i], input) >= 0) {
                    count = 0;
                    break;
                }
                parts[i] = word_from_mpz(factors[i]);
            }
        }
    }
    mpz_clear(input);
    Word rest = n;
    for (unsigned i = 0; i < count; ++i) {
        if (parts[i] <= 1 || parts[i] >= n || rest % parts[i]) return 0;
        rest /= parts[i];
    }
    return rest == 1 ? count : 0;
}
