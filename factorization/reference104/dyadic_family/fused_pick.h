struct fused_stats;
extern int fused_signed_ks(mpz_srcptr, uint32_t, uint32_t*, uint32_t*, int8_t*, uint32_t*, struct fused_stats*);
static int signed_native_pick(mpz_srcptr n, uint32_t size_base, uint32_t *magnitude,
                              uint32_t *res, int8_t *legendre, uint32_t *known) {
    const size_t bits = mpz_sizeinbase(n, 2);
    if (bits < 72 || bits > 128) {
        *magnitude = ks_multiplier_with_residues(n, size_base, res, legendre, known);
        return 1;
    }
    return fused_signed_ks(n, size_base, magnitude, res, legendre, known, NULL);
}
