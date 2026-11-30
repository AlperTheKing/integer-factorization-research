#include <limits.h>
#include <stdlib.h>
#include <flint/fmpz.h>
#include <flint/fmpz_factor.h>
#include <flint/qsieve.h>
#include <flint/ulong_extras.h>
typedef __uint128_t wide;
static int valid_pair(wide n, unsigned long p, unsigned long q)
{
    return p != q && (wide)p*q == n && n_is_prime(p) && n_is_prime(q);
}
#include "flint_qs_adapter.c"

int main(void)
{
    fmpz_factor_t parts;
    unsigned long p, q;
    fmpz_factor_init(parts);
    if (complete_qs_result(77, parts, &p, &q) != 2) abort();
    _fmpz_factor_append_ui(parts, 7, 1);
    if (complete_qs_result(77, parts, &p, &q) != 1 || p!=7 || q!=11) abort();
    _fmpz_factor_append_ui(parts, 11, 1);
    if (complete_qs_result(77, parts, &p, &q) != 0) abort();
    fmpz_factor_clear(parts);
    /* Exercise the real library's small-factor returns for 2 and 3. */
    for (unsigned long n=21; n<=22; ++n) {
        fmpz_t input;
        fmpz_init_set_ui(input, n);
        fmpz_factor_init(parts);
        qsieve_factor(parts, input);
        if (complete_qs_result(n, parts, &p, &q) != 0) abort();
        fmpz_factor_clear(parts);
        fmpz_clear(input);
    }
    return 0;
}
