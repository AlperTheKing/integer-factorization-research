#include <stdint.h>

#include <flint/fmpz.h>
#include <flint/fmpz_factor.h>

typedef struct { uint64_t w[4]; } words4;

_Static_assert(sizeof(ulong) == sizeof(uint64_t), "requires 64-bit FLINT limbs");

void width130_flint_init(void) {
    flint_set_num_threads(1);
}

/* Return one factor of a distinct semiprime in the 130-bit study.
   A zero result signals an unsupported input or unexpected output. */
words4 width130_flint_factor(words4 input) {
    words4 out = {{0}};
    if (input.w[3] != 0 || input.w[2] < 2 || input.w[2] > 3)
        return out;

    ulong limbs[4] = {input.w[0], input.w[1], input.w[2], 0};
    fmpz_t n, product;
    fmpz_factor_t factors;
    fmpz_init(n);
    fmpz_init(product);
    fmpz_factor_init(factors);
    fmpz_set_ui_array(n, limbs, 3);
    fmpz_factor(factors, n);
    if (factors->sign == 1 && factors->num == 2 &&
        factors->exp[0] == 1 && factors->exp[1] == 1) {
        fmpz_mul(product, factors->p, factors->p + 1);
        if (fmpz_equal(product, n)) {
            fmpz_get_ui_array(limbs, 4, factors->p);
            for (int i = 0; i < 4; ++i)
                out.w[i] = limbs[i];
        }
    }
    fmpz_factor_clear(factors);
    fmpz_clear(product);
    fmpz_clear(n);
    return out;
}
