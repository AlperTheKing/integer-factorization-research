/* Rust supplies a signed dependency for u^2 - kN = 4F. */
extern uint64_t monic_factor(uint64_t low, uint64_t high, _Bool multipoly);
extern uint32_t monic_work(uint32_t field);

uint64_t monic_extract(uint64_t low, uint64_t high,
                       const uint64_t *us, const int64_t *fs, const uint32_t *scales, size_t count)
{
    mpz_t n, x, square, y, g, tmp;
    if (!count) abort();
    mpz_inits(n, x, square, y, g, tmp, NULL);
    mpz_set_ui(n, high);
    mpz_mul_2exp(n, n, 64);
    mpz_add_ui(n, n, low);
    mpz_set_ui(x, 1);
    mpz_set_ui(square, 1);
    for (size_t i = 0; i < count; ++i) {
        mpz_mul_ui(x, x, us[i]);
        mpz_mod(x, x, n);
        mpz_mul_si(square, square, fs[i]);
    }
    if (mpz_sgn(square) <= 0) abort();
    mpz_sqrtrem(y, tmp, square);
    if (mpz_sgn(tmp)) abort();
    for (size_t i=0; i<count; ++i) mpz_mul_ui(y,y,scales[i]);
    mpz_mul_2exp(y, y, count);
    mpz_mod(y, y, n);
    mpz_mul(tmp, x, x);
    mpz_submul(tmp, y, y);
    if (!mpz_divisible_p(tmp, n)) abort();
    mpz_sub(tmp, x, y);
    mpz_gcd(g, tmp, n);
    uint64_t factor = 0;
    if (mpz_cmp_ui(g, 1) > 0 && mpz_cmp(g, n) < 0 && mpz_fits_ulong_p(g)) {
        factor = mpz_get_ui(g);
    }
    mpz_clears(n, x, square, y, g, tmp, NULL);
    return factor;
}
