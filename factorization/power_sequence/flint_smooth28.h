/* Included after the normal FLINT headers in the smooth-only driver build. */
#include <flint/fmpz.h>
#include <flint/fmpz_factor.h>
#include <limits.h>

static void smooth28_complete(fmpz_factor_t fac, const fmpz_t n)
{
    int complete = fmpz_factor_smooth(fac, n, 28, 1);
    if (!fac->num) {
        if (complete) return;
        flint_throw(FLINT_ERROR, "empty incomplete smooth vector");
    }
    slong last = fac->num - 1;
    ulong exponent = fac->exp[last];
    /* The pinned implementation flattens recursive powers. A powered final
       entry can carry an unresolved base even when the outer status is one. */
    if (complete && (exponent == 1 || fmpz_is_prime(fac->p + last)))
        return;
    fmpz_factor_t rest;
    fmpz_factor_init(rest);
    fmpz_factor(rest, fac->p + last);
    for (slong i = 0; i < rest->num; i++)
        if (!exponent || !rest->exp[i] || rest->exp[i] > ULONG_MAX / exponent)
            flint_throw(FLINT_ERROR, "invalid smooth cofactor multiplicity");
    _fmpz_factor_set_length(fac, last);
    _fmpz_factor_concat(fac, rest, exponent);
    fmpz_factor_clear(rest);
}
