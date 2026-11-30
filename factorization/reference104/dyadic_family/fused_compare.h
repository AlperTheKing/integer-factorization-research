int fused_compare(mpz_srcptr n, uint32_t size_base, uint32_t output[8]) {
    uint32_t known[2], mag[2], fused_mag, used;
    uint32_t residues[2][KS_NPRIMES], actual_res[KS_NPRIMES];
    int8_t chars[2][KS_NPRIMES], actual_char[KS_NPRIMES];
    double scores[2];
    struct fused_stats stats;
    mpz_t negative;
    mpz_init(negative);
    mpz_neg(negative, n);
    mag[0] = signed_ks_score(n, size_base, residues[0], chars[0], &known[0], &scores[0]);
    mag[1] = signed_ks_score(negative, size_base, residues[1], chars[1], &known[1], &scores[1]);
    mpz_clear(negative);
    int sign = fused_signed_ks(n, size_base, &fused_mag, actual_res, actual_char, &used, &stats);
    uint32_t pick = scores[1] > scores[0] + 1.12565524633589;
    if (sign != (pick ? -1 : 1) || fused_mag != mag[pick] || known[pick] != used ||
        memcmp(scores, stats.scores, sizeof(scores)) ||
        memcmp(mag, stats.magnitude, sizeof(mag)))
        return 0;
    for (uint32_t i=1; i<used; ++i)
        if (actual_res[i]!=residues[pick][i] || actual_char[i]!=chars[pick][i]) return 0;
    output[0]=size_base;
    output[1]=used;
    for (uint32_t k=0; k<2; ++k) {
        output[2+k]=mag[k];
        output[4+k]=stats.candidates[k];
        output[6+k]=stats.exact[k];
    }
    return sign*(int)fused_mag;
}
