/* Scratch observation of the fixed fixture manifest. No factor labels enter this code. */
static const char *const leaf_fixture[] = {LEAF_FIXTURE_NUMBERS};
static FILE *leaf_stream;
static u256 leaf_input, leaf_first, leaf_x, leaf_y;
static int leaf_active, leaf_attempt;
static const char *leaf_reason;
static vo208_stats_t leaf_first_stats;

int leaf_open(const char *file, unsigned idx) {
    if (idx >= sizeof leaf_fixture / sizeof leaf_fixture[0] || leaf_stream) return 0;
    leaf_stream = fopen(file, "w");
    if (!leaf_stream) return 0;
    leaf_input = u256_from_dec(leaf_fixture[idx]);
    leaf_first = u256_zero();
    memset(&leaf_first_stats, 0, sizeof(leaf_first_stats));
    leaf_attempt = 0;
    leaf_reason = "ended_before_dependency_split";
    return 1;
}

const char *leaf_close(vo208_stats_t *first) {
    *first = leaf_first_stats;
    if (!leaf_stream || fclose(leaf_stream) != 0) abort();
    leaf_stream = NULL;
    return leaf_reason;
}

static int leaf_enter(u256 n) {
    if (!leaf_stream || u256_cmp(n, leaf_input)) abort();
    if (++leaf_attempt == 1) return 1;
    leaf_reason = "native_retry";
    return 0;
}

static void leaf_dependency(vo_ctx208_t *ctx, vo208_stats_t *st, int row_id) {
    char x[80] = "", y[80] = "", g[80];
    if (leaf_active) {
        u256_to_dec(leaf_x, x, sizeof x);
        u256_to_dec(leaf_y, y, sizeof y);
    }
    u256_to_dec(ctx->found_factor, g, sizeof g);
    fprintf(leaf_stream, "%llu\t%llu\t%llu\t%d\t%d\t%d\t%d\t%s\t%s\t%s\t%llu\t%llu\t%llu\t%llu\t%llu\n",
            (unsigned long long)st->deps_tested, (unsigned long long)st->polys,
            (unsigned long long)st->families, row_id, ctx->n_lpfree, ctx->n_rels,
            leaf_active, x, y, g, (unsigned long long)st->cands,
            (unsigned long long)st->surv_cands, (unsigned long long)st->full_rels,
            (unsigned long long)st->lp1_rels, (unsigned long long)st->lp_cycles);
    if (u256_is_zero(leaf_first) && !u256_is_zero(ctx->found_factor)) {
        leaf_first = ctx->found_factor;
        leaf_first_stats = *st;
    }
    if (!u256_is_zero(leaf_first)) {
        if (st->deps_tested - leaf_first_stats.deps_tested == 24) {
            leaf_reason = "dependency_limit";
            ctx->found_factor = leaf_first;
        } else {
            ctx->found_factor = u256_zero();
        }
    }
}

static void leaf_poly_end(vo_ctx208_t *ctx, vo208_stats_t *stats) {
    if (!u256_is_zero(leaf_first) && u256_is_zero(ctx->found_factor) &&
        stats->polys - leaf_first_stats.polys == 512) {
        leaf_reason = "polynomial_limit";
        ctx->found_factor = leaf_first;
    }
}
