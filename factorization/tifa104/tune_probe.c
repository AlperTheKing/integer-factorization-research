/* Compare the numerical SIQS defaults with the official runtime lookup at each width. */
#include "siqs.h"
#include "tuning.h"
#include <stdio.h>
#include <string.h>

int main(int argc, char **argv)
{
    if (argc != 2) return 2;
    int expect_table = strcmp(argv[1], "builtin") != 0;
    mpz_t n;
    mpz_init(n);
    for (unsigned bits = 72; bits <= 104; bits++) {
        mpz_set_ui(n, 0);
        mpz_setbit(n, bits - 1);
        mpz_add_ui(n, n, 1);
        siqs_params_t p;
        set_siqs_params_to_default(n, &p);
        tuning_row_t row;
        int found = tifa_tuning_get_row("siqs", TIFA_TUNING_NCOLS_SIQS, bits,
                                        TIFA_TUNING_INTERP_SIQS, &row);
        if (found != expect_table) return 3;
        uint32_t values[] = {p.nprimes_in_base, p.sieve_half_width, p.threshold,
                             p.nprimes_tdiv, p.nrelations, p.use_large_primes, p.extra_primes_in_a};
        printf("%s\t%u\t%d", argv[1], bits, found);
        for (size_t i = 0; i < sizeof(values) / sizeof(values[0]); i++) {
            if (found && row.cols[i] != values[i]) return 4;
            printf("\t%u", values[i]);
        }
        putchar('\n');
    }
    mpz_clear(n);
    return ferror(stdout) != 0;
}
