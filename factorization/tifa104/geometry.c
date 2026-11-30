/* Read-only diagnostic included into the pinned siqs_sieve.c. Classify all
   threshold survivors of an actually filled half, including an unscanned tail. */
static void geometry_half(const siqs_sieve_t *s, uint32_t width) {
    if (s->nchunks != 1) abort();
    const siqs_poly_t *poly = s->poly;
    const int side = s->next_chunkno_to_fill > 0 ? 1 : -1;
    const int scale = poly->q2 ? 2 : 1;
    uint32_t counts[8][3] = {{0}};
    mpz_t base, y, g;
    mpz_inits(base, y, g, NULL);
    mpz_set_ui(base, 1);
    for (uint32_t i = 0; i < poly->factor_base->length; i++)
        mpz_mul_ui(base, base, poly->factor_base->data[i]);
    for (uint32_t i = 0; i < width; i++) {
        if (!(s->sieve->data[i] & 0x80)) continue;
        uint32_t *bin = counts[8 * i / width];
        bin[0]++;
        const long x = scale * (side > 0 ? (long)i : -(long)i - 1);
        mpz_mul_si(y, poly->a, x);
        mpz_addmul_ui(y, poly->b, 2);
        mpz_mul_si(y, y, x);
        mpz_add(y, y, poly->c);
        mpz_abs(y, y);
        if (!mpz_sgn(y)) continue;
        while (mpz_cmp_ui(y, 1) != 0) {
            mpz_gcd(g, y, base);
            if (mpz_cmp_ui(g, 1) == 0) break;
            mpz_divexact(y, y, g);
        }
        if (mpz_cmp_ui(y, 1) == 0) bin[1]++;
        else if (mpz_cmp_ui(y, 15000000) <= 0) bin[2]++;
    }
    gmp_fprintf(stderr, "H %d %u %d %Zd %Zd %Zd", side, width, scale,
                poly->a, poly->b, poly->c);
    for (uint32_t i = 0; i < 8; i++)
        fprintf(stderr, " %u %u %u", counts[i][0], counts[i][1], counts[i][2]);
    fputc('\n', stderr);
    mpz_clears(base, y, g, NULL);
}
