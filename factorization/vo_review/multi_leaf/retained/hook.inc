static _Thread_local partition *working;
#ifndef RETAIN_DEP_CAP
#define RETAIN_DEP_CAP 24
#endif
static _Thread_local u256 first_divisor;
static _Thread_local run_info report;

void fixture_details(run_info *out) { *out = report; }

/* Native gcd(X-Y,N), or the complement from X+Y, specifies the same split. */
static void fixture_after_dependency(vo_ctx208_t *ctx, vo208_stats_t *st, u256 n) {
    if (!working) return;
    u256 g = ctx->found_factor;
    if (!u256_is_zero(g)) {
        int status = 0;
        piece divisor = {g.w[0],g.w[1],0};
        if (u256_is_zero(first_divisor)) {
            first_divisor = g;
            memcpy(report.first,g.w,sizeof g.w);
            report.first_polys = st->polys;
            report.first_deps = st->deps_tested;
            u256 rem;
            u256 q = u256_divmod(n,g,&rem);
            if (!u256_is_zero(rem)) abort();
            if (g.w[2] | g.w[3] | q.w[2] | q.w[3]) status = -1;
            else status = fixture_seed(working,divisor,(piece){q.w[0],q.w[1],0});
        } else {
            status = (g.w[2] | g.w[3]) ? -1 : fixture_refine(working,divisor);
        }
        if (status != 0) {
            report.stop = status > 0 ? 1 : 2;
            return;
        }
        ctx->found_factor = u256_zero();
    }
    if (!u256_is_zero(first_divisor) && st->deps_tested >= report.first_deps + RETAIN_DEP_CAP) {
        report.stop = 3;
        ctx->found_factor = first_divisor;
    }
}

int fixture_collect(vo_ctx208_t *ctx, u256 n, u256 *ordinary, partition *state) {
    memset(&report,0,sizeof report);
    first_divisor = u256_zero();
    working = state;
    vo208_stats_t st;
    *ordinary = vo_siqs208_factor(ctx,n,&st);
    working = NULL;
    report.final_polys = st.polys;
    report.final_deps = st.deps_tested;
    report.blocks = (int)state->count;
    if (!report.stop) report.stop = 5;
    if (state->count == 0) {
        report.fallback = 1;
        return 0;
    }
    for (size_t i = 0; i < state->count; i++)
        report.fallback += !state->parts[i].prime;
    return 1;
}
