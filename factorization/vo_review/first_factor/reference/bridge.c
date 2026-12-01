/* Reuse the complete adapters unchanged. Each entry accepts only a fixed index. */
#ifdef REF_TIFA
#define fixture_call complete_call
#endif
#include "../../multi_leaf/reference/bridge.c"
#ifdef REF_TIFA
#undef fixture_call

int fixture_call(unsigned idx, int partial, uint64_t out[4][4]) {
    if (!partial) return complete_call(idx, 0, out);
    if (idx >= FIXTURE_COUNT) return 0;
    tifa_options_t options = {0};
    options.hint = TIFA_FACTOR_RANDOM;
    options.threads = 1;
    mpz_t n;
    mpz_init(n);
    mpz_import(n, 4, -1, sizeof(uint64_t), 0, 0, fixtures[idx]);
    mpz_array_t *values = alloc_mpz_array(8);
    ecode_t status = tifa_factor(values, NULL, n, FIND_SOME_FACTORS, &options);
    int count = 0;
    if (status == SOME_FACTORS_FOUND) {
        /* Normalize both split services to one returned divisor; the driver
           checks divisibility, calculates its complement and checks the labels. */
        for (size_t i = 0; i < values->length; ++i) {
            if (mpz_cmp_ui(values->data[i], 1) > 0 && mpz_cmp(values->data[i], n) < 0) {
                count = copy_positive_list(values->data + i, 1, out);
                break;
            }
        }
    }
    free_mpz_array(values);
    mpz_clear(n);
    return count;
}
#endif
