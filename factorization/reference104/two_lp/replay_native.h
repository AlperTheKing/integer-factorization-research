/* Added to a private copy of each complete, released SIQS translation unit. */
#include <mach/mach_time.h>

static uint64_t replay_gcd(uint64_t a, uint64_t b) {
    while (b) {
        uint64_t r = a % b;
        a = b;
        b = r;
    }
    return a;
}

int replay_resolve(const uint64_t *inputs, size_t count, uint32_t bits, uint32_t pmax,
                   uint64_t limit, uint64_t residual, uint64_t *outputs,
                   uint64_t *statistics, int measure) {
    if (!pmax || limit > UINT64_MAX / pmax || residual != limit * pmax) return 0;
    siqs_ctx_t ctx = {0};
    ctx.largest_fb_prime = pmax;
    ctx.params.bits = bits;
    ctx.params.large_prime_bound = limit;
    ctx.params.smooth_bound = residual;
    ctx.params.max_large_primes = 2;
    mpz_t value;
    mpz_init2(value, 64);
    mach_timebase_info_data_t scale;
    if (measure && (mach_timebase_info(&scale) || !scale.denom)) { mpz_clear(value); return 0; }
    uint64_t t0 = measure ? mach_absolute_time() : 0;
    for (size_t i = 0; i < count; ++i) {
        uint64_t a, b, n = inputs[i];
        mpz_set_ui(value, n);
        int status = siqs_resolve_cofactor_outcome(&ctx, value, &a, &b);
        if (status == SIQS_COFACTOR_RESOLVED &&
            (a <= 1 || b <= 1 || n % a || n / a != b || replay_gcd(n, a) != a)) {
            mpz_clear(value);
            return 0;
        }
        outputs[3*i] = status;
        outputs[3*i+1] = status == SIQS_COFACTOR_RESOLVED ? a : 0;
        outputs[3*i+2] = status == SIQS_COFACTOR_RESOLVED ? b : 0;
    }
    statistics[0] = measure ? (uint64_t)((__uint128_t)(mach_absolute_time()-t0)*scale.numer/scale.denom) : 0;
    statistics[1] = ctx.split_attempts;
    statistics[2] = ctx.split_square;
#if REPLAY_RATIONAL
    statistics[3] = ctx.split_rational;
#else
    statistics[3] = 0;
#endif
    statistics[4] = ctx.split_ecm;
    statistics[5] = ctx.split_siqs;
    statistics[6] = ctx.split_rejected;
    statistics[7] = ctx.split_fail;
    mpz_clear(value);
    return 1;
}
