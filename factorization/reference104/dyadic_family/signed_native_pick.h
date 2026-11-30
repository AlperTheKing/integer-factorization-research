/* The caller keeps its original positive modulus. For a negative candidate,
   the known residues passed to factor-base construction must also be signed. */
static int signed_native_pick(mpz_srcptr n, uint32_t size_base, uint32_t *magnitude,
                              uint32_t *res, int8_t *legendre, uint32_t *known)
{
    const size_t bits = mpz_sizeinbase(n, 2);
    const int mode = (bits >= 72 && bits <= 128) ? SIGN_MODE : 0;
    if (mode < 2) {
        *magnitude = ks_multiplier_with_residues(n, size_base, res, legendre, known);
        return 1;
    }
    extern uint32_t signed_ks_score(mpz_srcptr, uint32_t, uint32_t*, int8_t*, uint32_t*, double*);
    mpz_t opposite;
    mpz_init(opposite);
    mpz_neg(opposite, n);
    uint32_t alternate_res[KS_NPRIMES], alternate_known;
    int8_t alternate_legendre[KS_NPRIMES];
    double negative_score, positive_score;
    uint32_t negative = signed_ks_score(opposite, size_base, alternate_res, alternate_legendre,
                                        &alternate_known, &negative_score);
    mpz_clear(opposite);
    if (mode == 3) {
        *magnitude = signed_ks_score(n, size_base, res, legendre, known, &positive_score);
        if (negative_score <= positive_score + 1.12565524633589) return 1;
    }
    *magnitude = negative;
    *known = alternate_known;
    for (uint32_t i = 1; i < alternate_known; ++i) {
        res[i] = alternate_res[i];
        legendre[i] = alternate_legendre[i];
    }
    return -1;
}
