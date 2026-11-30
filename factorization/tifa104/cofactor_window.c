/* Included by the diagnostic sieve translation unit after single_rust_fill. */
static unsigned cw_number, cw_limit;
static const char *cw_next_limit;
static int cw_started;

void cw_start(mpz_srcptr n, unsigned k, unsigned lp, const uint32_t *fb, unsigned nf)
{
    if (!cw_started) { cw_next_limit = getenv("COFACTOR_WINDOW_LIMITS"); cw_started = 1; }
    cw_limit = 0;
    if (cw_next_limit) {
        char *end = NULL;
        cw_limit = (unsigned)strtoul(cw_next_limit, &end, 10);
        if (end == cw_next_limit || (*end && *end != ',')) abort();
        cw_next_limit = *end ? end + 1 : end;
    }
    cw_number = 0;
    gmp_fprintf(stderr,"C %Zx %u %u",n,k,lp);
    for (uint32_t i=0; i<nf; ++i) fprintf(stderr," %u",fb[i]);
    fputc('\n',stderr);
}

static void cw_filled(siqs_sieve_t *s)
{
    siqs_poly_t *poly = s->poly;
    int sign = s->next_chunkno_to_fill;
    if (!single_rust_fill(s) || (sign != 1 && sign != -1)) abort();
    unsigned width = s->endlast + 1;
    if (!width || width > s->sieve->length) abort();
    ++cw_number;
    gmp_fprintf(stderr,"H %u %d %u %u %u %Zx %Zx %Zx\n",cw_number,sign,width,
                s->threshold,(unsigned)poly->q2,poly->a,poly->b,poly->c);
    if (cw_number > cw_limit) return;
    uint32_t *score = calloc(width, sizeof(*score));
    if (!score) abort();
    for (uint32_t i = s->first_sieved; i < s->nprimes_no_buckets; ++i) {
        int skip = 0;
        for (uint32_t j=0; j<poly->nprimes_in_a; ++j) skip |= i == poly->idx_of_a[j];
        if (skip) continue;
        uint32_t p = poly->factor_base->data[i], logp = s->log_primes->data[i];
        const int32_t roots[2] = {poly->sol1->data[i], poly->sol2->data[i]};
        for (unsigned j=0; j<2; ++j) {
            if (roots[j] < 0 || (uint32_t)roots[j] >= p) abort();
            unsigned first = sign>0 ? (unsigned)roots[j] : p-1-(unsigned)roots[j];
            for (uint32_t x=first; x<width; x+=p) score[x] += logp;
        }
    }
    unsigned max_score = 0, near = 0, threshold = s->threshold;
    if (threshold < 8 || threshold >= 128) abort();
    for (unsigned i=0; i<width; ++i) {
        unsigned physical = s->sieve->data[i];
        unsigned sum = score[i];
        if (sum > max_score) max_score = sum;
        if ((uint8_t)(threshold-sum) != physical) abort();
        for (unsigned d=0; d<=8; d+=4) {
            if (((uint8_t)(physical-d) >> 7) != (sum > threshold-d)) abort();
        }
        if (sum <= threshold-8) continue;
        long x = sign>0 ? (long)i : -1L-(long)i;
        fprintf(stderr,"W %u %ld %u %u\n",i,x,physical,sum);
        ++near;
    }
    fprintf(stderr,"V %u %u %u\n",cw_number,max_score,near);
    free(score);
}
