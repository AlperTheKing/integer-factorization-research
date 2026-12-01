/* Diagnostic driver. The generated input list contains exactly the published fixtures. */
#include <stdio.h>
#include <gmp.h>
#include <tifa_factor.h>
#include "fixture_numbers.h"

static mpz_t root;
static unsigned index_in_manifest;
static int reported_split;

void observe_root(mpz_srcptr n, const char *method, int level, int k, unsigned b1,
                  int dependency, int success, mpz_srcptr factor) {
    if (reported_split || mpz_cmp(n, root) != 0) return;
    printf("event\t%u\t%s\t%d\t%d\t%u\t%d\t%d\t",
           index_in_manifest, method, level, k, b1, dependency, success);
    if (success) mpz_out_str(stdout, 10, factor);
    putchar('\n');
    reported_split = success;
}

int main(void) {
    mpz_init(root);
    for (unsigned j = 0; j < sizeof(fixture_numbers) / sizeof(fixture_numbers[0]); ++j) {
        index_in_manifest = j;
        reported_split = 0;
        if (mpz_set_str(root, fixture_numbers[j], 10) != 0) return 1;
        tifa_options_t options = {0};
        options.hint = TIFA_FACTOR_RANDOM;
        options.threads = 1;
        mpz_array_t *factors = alloc_mpz_array(8);
        uint32_array_t *powers = alloc_uint32_array(8);
        ecode_t status = tifa_factor(factors, powers, root, FIND_COMPLETE_FACTORIZATION, &options);
        if (status != COMPLETE_FACTORIZATION_FOUND || factors->length != powers->length) return 2;
        printf("leaves\t%u", j);
        for (unsigned i = 0; i < factors->length; ++i) {
            if (powers->data[i] != 1) return 3;
            putchar('\t');
            mpz_out_str(stdout, 10, factors->data[i]);
        }
        putchar('\n');
        free_uint32_array(powers);
        free_mpz_array(factors);
    }
    mpz_clear(root);
    return 0;
}
