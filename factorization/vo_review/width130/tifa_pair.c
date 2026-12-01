#include <stdint.h>
#include <tifa_factor.h>

typedef struct { uint64_t w[4]; } words4;

/* One unhinted complete TIFA call on a 130-bit, two-prime fixture. */
words4 width130_tifa_factor(words4 input) {
    words4 out = {{0}};
    if (input.w[3] != 0 || input.w[2] < 2 || input.w[2] > 3)
        return out;

    tifa_options_t options = {0};
    options.hint = TIFA_FACTOR_RANDOM;
    options.threads = 1;
    mpz_t n, product;
    mpz_inits(n, product, NULL);
    mpz_import(n, 3, -1, sizeof(uint64_t), 0, 0, input.w);

    mpz_array_t *factors = alloc_mpz_array(8);
    uint32_array_t *mult = alloc_uint32_array(8);
    ecode_t status = tifa_factor(factors, mult, n, FIND_COMPLETE_FACTORIZATION, &options);
    if (status == COMPLETE_FACTORIZATION_FOUND && factors->length == 2 &&
        mult->length == 2 && mult->data[0] == 1 && mult->data[1] == 1 &&
        mpz_cmp_ui(factors->data[0], 1) > 0 && mpz_cmp_ui(factors->data[1], 1) > 0) {
        mpz_mul(product, factors->data[0], factors->data[1]);
        if (mpz_cmp(product, n) == 0)
            mpz_export(out.w, NULL, -1, sizeof(uint64_t), 0, 0, factors->data[0]);
    }
    free_mpz_array(factors);
    free_uint32_array(mult);
    mpz_clears(product, n, NULL);
    return out;
}
