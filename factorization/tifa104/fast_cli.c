/* Minimal consumer of the regular TIFA API. No labeled manifest or FLINT. */
#include <stdio.h>
#include <string.h>
#include <tifa_factor.h>

int main(int argc, char **argv)
{
    const int balanced = argc == 3 && !strcmp(argv[1], "--balanced");
    if (argc != 2 && !balanced) {
        fputs("usage: tifa-fast [--balanced] POSITIVE_DECIMAL_OR_0xHEX\n", stderr);
        return 2;
    }
    const char *input = argv[argc - 1];
    int base = 10;
    if (input[0] == '0' && (input[1] == 'x' || input[1] == 'X')) {
        input += 2;
        base = 16;
    }
    mpz_t n, product, power;
    mpz_inits(n, product, power, NULL);
    if (mpz_set_str(n, input, base) || mpz_cmp_ui(n, 2) < 0) {
        fputs("expected an integer of at least two\n", stderr);
        mpz_clears(n, product, power, NULL);
        return 2;
    }
    mpz_array_t *factors = alloc_mpz_array(8);
    uint32_array_t *mult = alloc_uint32_array(8);
    const tifa_options_t opts = {.threads = 1,
        .hint = balanced ? TIFA_FACTOR_BALANCED : TIFA_FACTOR_RANDOM};
    const ecode_t status = tifa_factor(factors, mult, n, FIND_COMPLETE_FACTORIZATION, &opts);
    int ok = 0;
    if (status == NO_FACTOR_FOUND && mpz_probab_prime_p(n, 32) > 0) {
        gmp_printf("%Zd\t1\n", n);
        ok = 1;
    } else if (status == COMPLETE_FACTORIZATION_FOUND && factors->length &&
               factors->length == mult->length) {
        mpz_set_ui(product, 1);
        for (uint32_t i = 0; i < factors->length; ++i) {
            unsigned long e = mult->data[i];
            if (!e || !mpz_probab_prime_p(factors->data[i], 32)) break;
            mpz_pow_ui(power, factors->data[i], e);
            mpz_mul(product, product, power);
            if (i + 1 == factors->length) ok = mpz_cmp(product, n) == 0;
        }
        if (ok) {
            for (uint32_t i = 0; i < factors->length; ++i)
                gmp_printf("%Zd\t%u\n", factors->data[i], (unsigned)mult->data[i]);
        }
    }
    if (!ok) fprintf(stderr, "incomplete or unverified factorization (TIFA status %d)\n", (int)status);
    free_mpz_array(factors);
    free_uint32_array(mult);
    mpz_clears(n, product, power, NULL);
    return ok ? 0 : 1;
}
