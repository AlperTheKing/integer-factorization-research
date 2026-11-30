enum interval_mode {
    INTERVAL_THIRD_FULL, INTERVAL_QUARTER_FULL, INTERVAL_THIRD_SCALED,
    INTERVAL_QUARTER_SCALED, INTERVAL_HALF_SCALED, INTERVAL_ONE_THIRD_SCALED
};
static _Thread_local unsigned interval_active;

static void interval_apply(siqs_parameters_t *p, unsigned mode, const siqs_policy_band_t *profile) {
    if (p->bits < 144 || p->bits > 192) return;
    unsigned divisor;
    switch (mode) {
    case INTERVAL_THIRD_FULL:
    case INTERVAL_THIRD_SCALED:
    case INTERVAL_ONE_THIRD_SCALED:
        divisor=3; break;
    case INTERVAL_QUARTER_FULL:
    case INTERVAL_QUARTER_SCALED:
        divisor=4; break;
    case INTERVAL_HALF_SCALED:
        divisor=2; break;
    default:
        croak("invalid factor-base and interval choice");
        return;
    }
    p->max_large_primes = mode == INTERVAL_ONE_THIRD_SCALED ? 1 : 2;
    p->fb_size /= divisor;
    p->target_relations = p->fb_size + 1U + p->relation_extra;
    if (mode != INTERVAL_THIRD_FULL && mode != INTERVAL_QUARTER_FULL) {
        const siqs_policy_band_t *band=profile ? profile : siqs_policy_band(p->bits);
        const uint32_t floor=band->half_interval_floor ? band->half_interval_floor : 4096U;
        uint32_t value=(p->half_interval / divisor) & ~(SIQS_SIEVE_ALIGN-1U);
        p->half_interval = value < floor ? floor : value;
    }
}
