/* Expose the same routine timed by the supplied CLI. The benchmark supplies
 * labelled 130-bit semiprimes and checks both output primes independently. */
#define main width130_unused_cli_main
#include "vo_factor.c"
#undef main

struct width_vo_context {
    vo_ctx128_t *small;
    vo_ctx208_t *large;
};

void width_vo_destroy(struct width_vo_context *ctx) {
    if (ctx) {
        vo_ctx128_destroy(ctx->small);
        vo_ctx208_destroy(ctx->large);
        free(ctx);
    }
}

struct width_vo_context *width_vo_create(void) {
    struct width_vo_context *ctx = calloc(1, sizeof(*ctx));
    if (!ctx) return NULL;
    vo_siqs128_global_init();
    vo_siqs208_global_init();
    ctx->small = vo_ctx128_create();
    ctx->large = vo_ctx208_create();
    if (!ctx->small || !ctx->large) {
        width_vo_destroy(ctx);
        return NULL;
    }
    return ctx;
}

u256 width_vo_factor(struct width_vo_context *ctx, u256 n) {
    u256 factors[MAX_FACTORS];
    int count = 0;
    if (ctx && u256_bitlen(n) == 130 &&
        vo_factor_complete(ctx->small, ctx->large, n, factors, &count) &&
        count == 2 && u256_bitlen(factors[0]) + u256_bitlen(factors[1]) <= 131 &&
        u256_cmp(u256_mul_exact(factors[0], factors[1]), n) == 0) {
        return factors[0];
    }
    return u256_from_u64(0);
}
