/* Reference paint in actual polynomial coordinates before comparing score bytes. */
static unsigned char *expected_scores(const siqs_sieve_t *s) {
    const siqs_poly_t *poly = s->poly;
    const uint32_t width = s->sieve->length;
    unsigned char *scores = malloc(width);
    if (scores == NULL) abort();
    memcpy(scores, s->sieve->data, width);
    for (uint32_t i = s->first_sieved; i < s->nprimes_no_buckets; i++) {
        bool active = true;
        for (uint32_t j = 0; j < poly->nprimes_in_a; j++) {
            if (poly->idx_of_a[j] == i) active = false;
        }
        if (!active) continue;
        const int64_t p = poly->factor_base->data[i];
        const int32_t roots[] = {poly->sol1->data[i], poly->sol2->data[i]};
        const unsigned char logp = s->log_primes->data[i];
        for (unsigned k = 0; k < 2; k++) {
            const int64_t r = roots[k];
            if (r < 0 || r >= p) abort();
            if (s->next_chunkno_to_fill > 0) {
                for (int64_t x = r; x < width; x += p) scores[x] -= logp;
            } else {
                for (int64_t x = r - p; x >= -(int64_t)width; x -= p) scores[-x - 1] -= logp;
            }
        }
    }
    return scores;
}
