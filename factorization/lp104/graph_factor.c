/* Offline verification helper. Input: positive decimal residuals, one per line.
   Output: residual followed by proven prime/exponent pairs. */
#include <flint/fmpz.h>
#include <flint/fmpz_factor.h>
#include <stdio.h>

int main(void)
{
    char input[256];
    fmpz_t n;
    fmpz_factor_t f;
    fmpz_init(n);
    fmpz_factor_init(f);
    while (scanf("%255s", input) == 1) {
        if (fmpz_set_str(n, input, 10) || fmpz_cmp_ui(n, 2) < 0)
            return 1;
        fmpz_factor(f, n);
        fmpz_fprint(stdout, n);
        for (slong j = 0; j < f->num; ++j) {
            if (!fmpz_is_prime(f->p + j) || f->exp[j] == 0)
                return 1;
            putchar(' ');
            fmpz_fprint(stdout, f->p + j);
            printf(" %lu", (unsigned long) f->exp[j]);
        }
        putchar('\n');
    }
    fmpz_factor_clear(f);
    fmpz_clear(n);
    return ferror(stdin) || ferror(stdout);
}
