/* The factorization entry saves/restores this per-caller choice. Only setup reads
 * it. PSI QS workers receive a copy of the resolved parameters, not this state. */
enum reduced_mode {
    REDUCED_ONE_FULL, REDUCED_TWO_FULL, REDUCED_ONE_HALF, REDUCED_TWO_HALF,
    REDUCED_ONE_THREEQUARTERS, REDUCED_TWO_THREEQUARTERS, REDUCED_TWO_HALF_K2
};
static _Thread_local unsigned reduced_active;

static void reduced_apply(siqs_parameters_t *p, unsigned mode) {
    if (p->bits < 144 || p->bits > 192) return;
    unsigned numerator, denominator;
    switch (mode) {
    case REDUCED_ONE_FULL:
    case REDUCED_TWO_FULL:
        numerator=1; denominator=1; break;
    case REDUCED_ONE_HALF:
    case REDUCED_TWO_HALF:
    case REDUCED_TWO_HALF_K2:
        numerator=1; denominator=2; break;
    case REDUCED_ONE_THREEQUARTERS:
    case REDUCED_TWO_THREEQUARTERS:
        numerator=3; denominator=4; break;
    default:
        croak("invalid reduced factor-base selection");
        return;
    }
    p->max_large_primes = mode==REDUCED_ONE_FULL || mode==REDUCED_ONE_HALF ||
                           mode==REDUCED_ONE_THREEQUARTERS ? 1 : 2;
    p->fb_size = (uint32_t)((uint64_t)p->fb_size * numerator / denominator);
    p->target_relations = p->fb_size + 1U + p->relation_extra;
    if (mode==REDUCED_TWO_HALF_K2) p->lp_multiplier *= 2.0;
}
