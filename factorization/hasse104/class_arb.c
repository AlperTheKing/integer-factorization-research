/* Arb/Acb operations for the scalar product in class_direct.rs, on 64-bit Unix.
   The caller selects a single FLINT thread. No object escapes this call. */
#include <stddef.h>
#include <stdint.h>
#include <flint/acb.h>
#include <flint/acb_modular.h>
#include <flint/fmpz.h>

_Static_assert(sizeof(ulong) == sizeof(uint64_t), "64-bit FLINT required");
_Static_assert(sizeof(slong) == sizeof(int64_t), "64-bit FLINT required");

struct form_orbit {
    uint64_t a, b, multiplicity;
};

int
class_arb_attempt(uint64_t n, int64_t j, const struct form_orbit *forms,
                  size_t length, int64_t precision, int cube_root, uint64_t *residue)
{
    arb_t sqrt_n, product, factor, displacement;
    acb_t tau, singular_j;
    fmpz_t integer;
    int status = 0;

    arb_init(sqrt_n);
    arb_init(product);
    arb_init(factor);
    arb_init(displacement);
    acb_init(tau);
    acb_init(singular_j);
    fmpz_init(integer);

    arb_sqrt_ui(sqrt_n, n, precision);
    arb_one(product);
    for (size_t i = 0; i < length; i++) {
        const struct form_orbit *f = forms + i;
        arb_set_si(acb_realref(tau), -(slong) f->b);
        arb_div_ui(acb_realref(tau), acb_realref(tau), 2 * f->a, precision);
        arb_div_ui(acb_imagref(tau), sqrt_n, f->a, precision);
        acb_modular_j(singular_j, tau, precision);
        arb_sub_si(displacement, acb_realref(singular_j), j, precision);

        if (f->multiplicity == 2) {
            /* The pair contributes (Re(j(tau)) - j)^2 + Im(j(tau))^2. */
            arb_sqr(factor, displacement, precision);
            arb_addmul(factor, acb_imagref(singular_j), acb_imagref(singular_j), precision);
        } else {
            /* Boundary forms are fixed by complex conjugation modulo SL_2(Z). */
            if (!arb_contains_zero(acb_imagref(singular_j))) {
                status = -1;
                goto cleanup;
            }
            arb_neg(factor, displacement);
        }
        arb_mul(product, product, factor, precision);
    }

    if (cube_root) {
        /* At j = 0 the CM points here have discriminant divisible by 4,
           whereas j = 0 has endomorphism discriminant -3. */
        int negative = arb_is_negative(product);
        if (!negative && !arb_is_positive(product))
            goto cleanup;
        arb_abs(product, product);
        arb_root_ui(product, product, 3, precision);
        if (negative)
            arb_neg(product, product);
    }

    if (arb_get_unique_fmpz(integer, product)) {
        *residue = fmpz_fdiv_ui(integer, n);
        status = 1;
    }

cleanup:
    fmpz_clear(integer);
    acb_clear(singular_j);
    acb_clear(tau);
    arb_clear(displacement);
    arb_clear(factor);
    arb_clear(product);
    arb_clear(sqrt_n);
    return status;
}
