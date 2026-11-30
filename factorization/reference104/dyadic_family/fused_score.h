/* Included in funcs.c after the native Knuth-Schroeppel tables. */
#define FUSED_GROUPS ((KS_NPRIMES + 6) / 8)
#define FUSED_UNIT (1U << 24)

static uint32_t fused_sum[FUSED_GROUPS][256];
static uint32_t fused_div_prefix[KS_MAX_MULTS][FUSED_GROUPS + 1];
static uint8_t fused_plus[KS_MAX_MULTS][FUSED_GROUPS];
static uint8_t fused_div[KS_MAX_MULTS][FUSED_GROUPS];
static uint8_t fused_flip[FUSED_GROUPS];
static double fused_initial[KS_MAX_MULTS][8];
static pthread_once_t fused_once = PTHREAD_ONCE_INIT;

static void fused_init(void) {
    pthread_once(&ks_once, ks_init);
    for (uint32_t g = 0; g < FUSED_GROUPS; ++g) {
        for (uint32_t bit = 0; bit < 8; ++bit) {
            const uint32_t i = 1 + 8*g + bit;
            if (i >= KS_NPRIMES) break;
            const uint8_t flag = 1U << bit;
            const uint32_t w = (uint32_t)(ks_logp[i] * FUSED_UNIT + 0.5);
            for (uint32_t sub = 0; sub < flag; ++sub)
                fused_sum[g][sub | flag] = fused_sum[g][sub] + w;
            if ((first_primes[i] & 3U) == 3) fused_flip[g] |= flag;
            for (uint32_t c = 0; c < ks_nmults; ++c) {
                if (ks_legendre[c][i] > 0) fused_plus[c][g] |= flag;
                if (ks_legendre[c][i] == 0) fused_div[c][g] |= flag;
            }
        }
        for (uint32_t c = 0; c < ks_nmults; ++c)
            fused_div_prefix[c][g+1] = fused_div_prefix[c][g]
                                     + fused_sum[g][fused_div[c][g]];
    }
    for (uint32_t c = 0; c < ks_nmults; ++c) {
        const double logtwo = log(2.0);
        for (uint32_t r = 0; r < 8; ++r) {
            double v = -0.5 * log((double)ks_mults[c]);
            switch (r) {
                case 1: v += 2.0 * logtwo; break;
                case 5: v += logtwo; break;
                case 3: case 7: v += 0.5 * logtwo; break;
                default: break;
            }
            fused_initial[c][r] = v;
        }
    }
}

struct fused_stats {
    uint32_t candidates[2], exact[2], magnitude[2];
    double scores[2];
};

int fused_signed_ks(mpz_srcptr n, uint32_t size_base, uint32_t *magnitude,
                    uint32_t *res, int8_t *legendre, uint32_t *known,
                    struct fused_stats *stats) {
    pthread_once(&fused_once, fused_init);
    const uint32_t nprimes = MIN(2 * size_base + 1, KS_NPRIMES);
    const uint32_t count = nprimes - 1;
    const uint32_t groups = (count + 7) / 8;
    const uint32_t full = count / 8;
    const uint8_t tail = (uint8_t)((1U << (count % 8)) - 1);
    const bool any_residue = mpz_sizeinbase(n, 2) >= KS_ANY_RESIDUE_BITSIZE;
    const uint32_t r8 = mpz_fdiv_ui(n, 8);
    uint8_t n_plus[FUSED_GROUPS] = {0}, nonzero[FUSED_GROUPS] = {0};
    int8_t symbol[KS_NPRIMES];
    for (uint32_t i = 1; i < nprimes; ++i) {
        const uint32_t p = first_primes[i];
        const uint32_t r = mpz_fdiv_ui(n, p);
        const uint32_t b = ks_qr_offset[i] + r;
        const uint32_t g = (i-1)/8;
        const uint8_t flag = 1U << ((i-1)%8);
        res[i] = r;
        symbol[i] = r == 0 ? 0 : ((ks_qr[b/64] >> (b%64)) & 1U) ? 1 : -1;
        if (r) nonzero[g] |= flag;
        if (symbol[i] == 1) n_plus[g] |= flag;
    }
    int64_t approx[2][KS_MAX_MULTS], top[2] = {INT64_MIN,INT64_MIN};
    uint32_t ncand[2] = {0,0}, exact[2] = {0,0};
    for (uint32_t c = 0; c < ks_nmults; ++c) {
        const uint32_t positive_r = (ks_mults[c] * r8) & 7;
        const uint32_t negative_r = (0U - positive_r) & 7;
        const bool pos = any_residue || positive_r == 1;
        const bool neg = any_residue || negative_r == 1;
        approx[0][c] = approx[1][c] = INT64_MIN;
        if (!pos && !neg) continue;
        uint32_t divided = fused_div_prefix[c][full];
        if (tail) divided += fused_sum[full][fused_div[c][full] & tail];
        /* For nprimes<300, nonzero and n_plus already zero out the final padding. */
        uint32_t positive = 0, negative = 0;
        for (uint32_t g = 0; g < groups; ++g) {
            const uint8_t valid = nonzero[g] & (uint8_t)~fused_div[c][g];
            const uint8_t same = (uint8_t)~(n_plus[g]^fused_plus[c][g]);
            if (pos) positive += fused_sum[g][same & valid];
            if (neg) negative += fused_sum[g][(same^fused_flip[g]) & valid];
        }
        if (pos) {
            const int64_t base = llround(fused_initial[c][positive_r]*FUSED_UNIT);
            const int64_t value = base + divided + 2*(int64_t)positive;
            approx[0][c] = value;
            if (value > top[0]) top[0] = value;
            ++ncand[0];
        }
        if (neg) {
            const int64_t base = llround(fused_initial[c][negative_r]*FUSED_UNIT);
            const int64_t value = base + divided + 2*(int64_t)negative;
            approx[1][c] = value;
            if (value > top[1]) top[1] = value;
            ++ncand[1];
        }
    }
    uint32_t winner[2] = {0,0};
    double high[2] = {0,0};
    const int64_t margin = 2*(int64_t)nprimes + 4;
    for (uint32_t side = 0; side < 2; ++side) {
        for (uint32_t c = 0; c < ks_nmults; ++c) {
            if (approx[side][c] < top[side] - margin) continue;
            const uint32_t residue = ((side ? 0U-r8 : r8) * ks_mults[c]) & 7;
            double score = fused_initial[c][residue];
            for (uint32_t i = 1; i < nprimes; ++i) {
                const int8_t ch = (side && (first_primes[i]&3U)==3) ? -symbol[i] : symbol[i];
                const int8_t kd = ks_legendre[c][i];
                score += kd == 0 ? ks_logp[i] : (kd * ch == 1 ? ks_logp2[i] : 0.0);
            }
            if (!exact[side] || score > high[side]) {
                high[side] = score;
                winner[side] = c;
            }
            ++exact[side];
        }
    }
    /* An odd square times k is a special case of the original positive selector.
       The score used to choose the sign remains the score from before this guard. */
    uint32_t k = ks_mults[winner[0]];
    if (k != 1 && mpz_divisible_ui_p(n, k)) {
        mpz_t q;
        mpz_init(q);
        mpz_divexact_ui(q, n, k);
        if (mpz_perfect_square_p(q)) winner[0] = 0;
        mpz_clear(q);
    }
    const uint32_t selected = high[1] > high[0] + 1.12565524633589;
    const uint32_t row = winner[selected];
    *magnitude = ks_mults[row];
    *known = nprimes;
    for (uint32_t i = 1; i < nprimes; ++i) {
        int8_t ch = symbol[i];
        if (selected) {
            if (res[i]) res[i] = first_primes[i] - res[i];
            if ((first_primes[i]&3U)==3) ch = -ch;
        }
        legendre[i] = ks_legendre[row][i] * ch;
    }
    if (stats) {
        for (uint32_t j = 0; j < 2; ++j) {
            stats->candidates[j] = ncand[j];
            stats->exact[j] = exact[j];
            stats->magnitude[j] = ks_mults[winner[j]];
            stats->scores[j] = high[j];
        }
    }
    return selected ? -1 : 1;
}
