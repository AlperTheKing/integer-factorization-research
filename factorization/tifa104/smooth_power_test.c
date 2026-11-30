// This file is appended inside the optional diagnostic translation unit.
// stdin supplies a factor base, signed candidates and independently derived cofactors.
#include <stdio.h>
extern size_t tifa_smooth_power_extra(const uint32_t*, size_t, uint32_t*, size_t);

int smooth_power_test(void) {
    unsigned nb, ny, contexts = 0;
    size_t tested = 0;
    while (scanf("%u %u", &nb, &ny) == 2) {
        if (!nb || !ny) return 2;
        uint32_t *fb = calloc(nb, sizeof(*fb));
        mpz_t *y = calloc(ny, sizeof(*y)), *res = calloc(ny, sizeof(*res));
        if (!fb || !y || !res) abort();
        mpz_t z, tmp, odd, candidate, leaf;
        mpz_inits(z, tmp, odd, candidate, leaf, NULL);
        mpz_set_ui(z, 1);
        for (unsigned i = 0; i < nb; ++i) {
            if (scanf("%u", &fb[i]) != 1) return 2;
            mpz_mul_ui(z, z, fb[i]);
        }
        uint32_t words[32];
        size_t nw = tifa_smooth_power_extra(fb, nb, words, 32);
        if (nw > 32) abort();
        for (size_t i = 0; i < nw; ++i) mpz_mul_ui(z, z, words[i]);
        for (unsigned i = 0; i < ny; ++i) {
            mpz_inits(y[i], res[i], NULL);
            if (gmp_scanf("%Zd %Zd", y[i], res[i]) != 2 || !mpz_sgn(y[i])) return 2;
        }
        smooth_block_t block;
        init_smooth_block(&block, z);
        for (unsigned i = 0; i < ny; ++i) {
            bool smooth = mpz_cmp_ui(res[i], 1) == 0;
            mpz_mod(leaf, z, y[i]);
            for (unsigned mode = 0; mode < 3; ++mode) {
                mpz_set_ui(candidate, 0);
                bool got = mode == 0
                    ? siqs_smooth_at(&block, y, i, ny, z, NULL, tmp, odd, candidate)
                    : siqs_smooth(y[i], z, mode == 1 ? leaf : NULL, tmp, odd, candidate);
                if (got != smooth || (!smooth && mpz_cmp(candidate, res[i]))) {
                    gmp_printf("case %u, mode %u, y=%Zd residual=%Zd observed=%Zd\n",
                                i, mode, y[i], res[i], candidate);
                    return 1;
                }
            }
        }
        clear_smooth_block(&block);
        for (unsigned i = 0; i < ny; ++i) mpz_clears(y[i], res[i], NULL);
        free(y); free(res); free(fb);
        mpz_clears(z, tmp, odd, candidate, leaf, NULL);
        ++contexts;
        tested += ny;
    }
    printf("%u contexts, %zu nonzero signed candidates, %zu branch checks\n",
           contexts, tested, 3*tested);
    return !contexts || ferror(stdin);
}
