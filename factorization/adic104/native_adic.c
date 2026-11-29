#include "native_plan.h"
#include <stdlib.h>

_Thread_local unsigned ad_mode, ad_tighten;
_Thread_local AdicStats ad_stats;

/* All moduli are at most 4096. */
static unsigned inverse(unsigned a, unsigned m)
{
    int old = m, rem = a, x = 0, y = 1;
    while (rem) {
        int q = old / rem, next = old - q * rem, t = x - q * y;
        old = rem; rem = next;
        x = y; y = t;
    }
    if (old != 1) abort();
    return x < 0 ? (unsigned)(x + (int)m) : (unsigned)x;
}

static unsigned modulus(int64_t value, unsigned m)
{
    int64_t r = value % (int64_t)m;
    return (unsigned)(r < 0 ? r + m : r);
}

static void prepare_odd(AdicPrime *entry, unsigned p, unsigned root,
                        unsigned weight, mpz_srcptr kn, int compressed)
{
    unsigned top = p, m = p;
    while (top <= 4096 / p) top *= p;
    unsigned residue = mpz_fdiv_ui(kn, top);
    unsigned derivative_inv = inverse((2 * root) % p, p);
    while (m < top) {
        unsigned next = m * p;
        unsigned delta = (residue % next + next - (root * root) % next) % next;
        root += m * (((delta / m) * derivative_inv) % p);
        m = next;
    }
    entry->p = p;
    entry->square = p * p;
    entry->top = top;
    entry->period = top / entry->square;
    entry->sqrt_kn = root;
    entry->logp = weight;
    if (!compressed) return;
    if (entry->period > AD_MAX_PERIOD) abort();
    /* At a point r + p^2 t, every nested lift beyond p^2 is just
       another factor of p in t minus the highest lift's phase. */
    for (unsigned t = 0; t < entry->period; ++t)
        entry->bonus[t] = (uint16_t)weight;
    for (unsigned d = p; d <= entry->period; d *= p)
        for (unsigned t = 0; t < entry->period; t += d)
            entry->bonus[t] += weight;
}

static void prepare_dyadic(AdicPlan *plan, mpz_srcptr kn, unsigned weight, int compressed)
{
    unsigned old[4] = {1, 3, 5, 7};
    plan->kn1024 = mpz_fdiv_ui(kn, 1024);
    plan->log2 = weight;
    if ((plan->kn1024 & 7) != 1) abort();
    unsigned last_mod = compressed ? 64 : 1024;
    for (unsigned m = 16, level = 0; m <= last_mod; m *= 2) {
        unsigned next[4], count = 0;
        for (unsigned j = 0; j < 4; ++j) {
            for (unsigned r = old[j]; r < m; r += m / 2) {
                if (((r * r - plan->kn1024) & (m - 1)) == 0) {
                    if (count == 4) abort();
                    next[count++] = r;
                }
            }
        }
        if (count != 4) abort();
        for (unsigned j = 0; j < 4; ++j) {
            old[j] = next[j];
            if (m >= 64) plan->dyadic_root[level][j] = next[j];
        }
        if (m >= 64) ++level;
    }
    if (!compressed) return;
    for (unsigned residue = 0; residue < 16; ++residue) {
        unsigned layers = 1;
        for (unsigned d = 2; d <= 16 && !(residue & (d - 1)); d *= 2)
            ++layers;
        plan->dyadic_bonus[residue] = (uint16_t)(layers * weight);
    }
}

void ad_prepare(AdicPlan *plan, mpz_srcptr kn, const uint16_t *fb,
                const uint8_t *weights, unsigned count, unsigned mode)
{
    if (mode > 6 || !count || fb[0] != 2) abort();
    const int compressed = !(mode & 1);
    plan->odd_count = 0;
    plan->cached_a = 0;
    if (mode && mode <= 4) {
        for (unsigned j = 1; j < count && fb[2 * j] <= 31; ++j) {
            if (plan->odd_count >= AD_MAX_ENTRIES) abort();
            prepare_odd(&plan->odd[plan->odd_count++], fb[2*j], fb[2*j+1],
                        weights[j], kn, compressed);
        }
    }
    if (mode >= 3) prepare_dyadic(plan, kn, weights[0], compressed);
}

/* The survivor evaluator tests the high bit. Never let these additional
   positive scores wrap a surviving byte below that threshold. */
static inline void add_weight(uint8_t *score, unsigned weight)
{
    unsigned value = *score + weight;
    *score = value > UINT8_MAX ? UINT8_MAX : (uint8_t)value;
}

static void mark_odd(const AdicPrime *entry, unsigned root, uint8_t *sieve,
                     unsigned len, int compressed)
{
    unsigned square = entry->square, weight = entry->logp;
    if (!compressed || entry->period == 1) {
        for (unsigned m = square; m <= entry->top; m *= entry->p)
            for (unsigned i = root % m; i < len; i += m)
                add_weight(sieve + i, weight);
        return;
    }
    unsigned period = entry->period, start = root % square;
    unsigned phase = root / square;
    unsigned t = phase ? period - phase : 0;
    for (unsigned i = start; i < len; i += square) {
        add_weight(sieve + i, entry->bonus[t]);
        if (++t == period) t = 0;
    }
}

static void mark_dyadic(const AdicPlan *plan, unsigned a, unsigned b,
                        unsigned disp, uint8_t *sieve, unsigned len, int compressed)
{
    unsigned ainv = plan->inv1024;
    if (!compressed) {
        for (unsigned level = 0, m = 64; level < AD_DYADIC_LEVELS; ++level, m *= 2)
            for (unsigned j = 0; j < 4; ++j) {
                unsigned r = (disp + ainv * (plan->dyadic_root[level][j] - b)) & (m - 1);
                for (unsigned i = r; i < len; i += m)
                    add_weight(sieve + i, plan->log2);
            }
        return;
    }
    for (unsigned j = 0; j < 4; ++j) {
        unsigned r = (disp + ainv * (plan->dyadic_root[0][j] - b)) & 63;
        unsigned axb = a * (r - disp) + b;
        unsigned residue = ((axb * axb - plan->kn1024) >> 6) & 15;
        /* Increment x by 64. The square's second difference vanishes
           modulo 1024, leaving a linear update to its quotient by 64. */
        unsigned delta = 2 * a * axb;
        for (unsigned i = r; i < len; i += 64) {
            add_weight(sieve + i, plan->dyadic_bonus[residue]);
            residue = (residue + delta) & 15;
        }
    }
}

void ad_apply(AdicPlan *plan, int64_t a, int64_t b, unsigned disp,
              uint8_t *sieve, unsigned len, unsigned mode)
{
    if (mode > 6 || !(a & 1)) abort();
    if (!mode) return;
    if (a != plan->cached_a) {
        for (unsigned i = 0; i < plan->odd_count; ++i) {
            AdicPrime *entry = &plan->odd[i];
            entry->ainv = inverse(modulus(a, entry->top), entry->top);
        }
        if (mode >= 3) plan->inv1024 = inverse((unsigned)a & 1023, 1024);
        plan->cached_a = a;
    }
    int compressed = !(mode & 1);
    for (unsigned i = 0; i < plan->odd_count; ++i) {
        const AdicPrime *entry = &plan->odd[i];
        unsigned m = entry->top, rb = modulus(b, m);
        unsigned offset = disp % m + (m - rb) * entry->ainv;
        unsigned root_delta = entry->sqrt_kn * entry->ainv;
        unsigned r1 = (offset + root_delta) % m;
        unsigned r2 = (offset + (m - entry->sqrt_kn) * entry->ainv) % m;
        mark_odd(entry, r1, sieve, len, compressed);
        mark_odd(entry, r2, sieve, len, compressed);
    }
    if (mode >= 3) mark_dyadic(plan, (unsigned)a, (unsigned)b, disp, sieve, len, compressed);
}
