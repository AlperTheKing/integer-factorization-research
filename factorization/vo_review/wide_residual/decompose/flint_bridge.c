/* Exact prime certificates and factorization of residuals of recorded norms. */
#include <stdint.h>
#include <stdlib.h>
#include <flint/fmpz.h>
#include <flint/fmpz_factor.h>
#include <flint/ulong_extras.h>

typedef struct { uint64_t hi, lo, exp; } prime_power;

size_t exterior(uint64_t hi, uint64_t lo, prime_power out[32])
{
    if (!hi) {
        if (lo == 1) return 0;
        n_factor_t f;
        n_factor_init(&f);
        n_factor(&f, lo, 1);
        if (f.num > 32) abort();
        for (int i = 0; i < f.num; ++i) {
            if (!n_is_prime(f.p[i])) abort();
            out[i] = (prime_power){0, f.p[i], f.exp[i]};
        }
        return f.num;
    }
    fmpz_t n;
    fmpz_factor_t f;
    fmpz_init(n);
    fmpz_set_uiui(n, hi, lo);
    fmpz_factor_init(f);
    fmpz_factor(f, n);
    if (f->num > 32) abort();
    for (slong i = 0; i < f->num; ++i) {
        ulong h, l;
        if (!fmpz_is_prime(f->p + i)) abort();
        fmpz_get_uiui(&h, &l, f->p + i);
        out[i] = (prime_power){h, l, f->exp[i]};
    }
    size_t count = f->num;
    fmpz_factor_clear(f);
    fmpz_clear(n);
    return count;
}
