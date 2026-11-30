/* GPL-compatible TIFA integration. Only called for 2 <= r <= 15,000,000. */
extern uint32_t tifa_lift_correction(uint32_t, uint32_t, uint32_t);

static bool lift_pair(mpz_t out, const mpz_t left, const mpz_t right,
                      const mpz_t n, uint32_t r)
{
    mpz_mul(out, left, right);
    const uint32_t t = tifa_lift_correction(r, (uint32_t)mpz_fdiv_ui(n, r),
                                               (uint32_t)mpz_fdiv_ui(out, r));
    const bool ok = t < r;
    if (ok) {
        mpz_addmul_ui(out, n, t);
        mpz_divexact_ui(out, out, r);
    }
#ifdef TIFA_CHECK_COFACTOR_LIFT
    mpz_t divisor, inverse, old;
    mpz_inits(divisor, inverse, old, NULL);
    mpz_set_ui(divisor, r);
    const bool old_ok = mpz_invert(inverse, divisor, n) != 0;
    if (old_ok != ok) abort();
    if (ok) {
        mpz_mul(old, left, right);
        mpz_mul(old, old, inverse);
        if (!mpz_congruent_p(out, old, n)) abort();
    }
    mpz_clears(divisor, inverse, old, NULL);
    fputs("checked lift\n", stderr);
#endif
    return ok;
}
