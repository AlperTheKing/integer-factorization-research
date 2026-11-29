/* Scalar Hittmeir section 3 search on the experiment's two-limb cofactors. */
#include "subsum.h"
#include <flint/ulong_extras.h>
#include <limits.h>
#include <math.h>
#include <string.h>

typedef __int128 Signed;
enum { OUTER = SSS_FB - SSS_SMALL - 1, WINDOW = 256 };

#ifdef SSS_TRACE
void sss_trace_progression(unsigned draw, unsigned flip, unsigned dropped,
                           const unsigned selected[SSS_CHOSEN], uint64_t M, uint64_t m, int64_t base);
void sss_trace_candidate(int64_t offset, unsigned hits);
#endif

Word sss_base(SssBase *b, Word n)
{
    if (n >> 104 || n <= UINT64_MAX) abort();
    b->n = n;
    if (!(n & 1)) return 2;
    uint64_t s = (uint64_t)sqrt((double)n);
    while ((Word)s * s < n) ++s;
    while ((Word)(s - 1) * (s - 1) >= n) --s;
    if ((Word)s * s == n) return s;
    b->ceil_root = s;
    b->p[0] = 2;
    b->root[0] = (unsigned)((s ^ 1) & 1);
    ulong p = 2;
    for (unsigned i = 1; i < SSS_FB;) {
        p = n_nextprime(p, 1);
        if (p > UINT_MAX / 128) abort();
        ulong a = n % p;
        if (!a) return p;
        ulong r = n_sqrtmod(a, p);
        if (!r) continue;
        unsigned shift = (unsigned)(s % p);
        unsigned u = (unsigned)((r + p - shift) % p), v = (unsigned)((2 * p - r - shift) % p);
        b->p[i] = (unsigned)p;
        b->root[i++] = u < v ? u : v;
    }
    return 0;
}

static uint64_t random_word(uint64_t *state)
{
    uint64_t z = (*state += UINT64_C(0x9e3779b97f4a7c15));
    z = (z ^ (z >> 30)) * UINT64_C(0xbf58476d1ce4e5b9);
    z = (z ^ (z >> 27)) * UINT64_C(0x94d049bb133111eb);
    return z ^ (z >> 31);
}

uint64_t sss_draw_seed(Word n)
{
    return (uint64_t)n ^ ((uint64_t)(n >> 64) * UINT64_C(0x9e3779b97f4a7c15))
           ^ UINT64_C(0xd1b54a32d192ed03);
}

void sss_draw_next(uint64_t *state, unsigned selected[SSS_CHOSEN])
{
    unsigned mask = 0;
    for (unsigned j = 0; j < SSS_CHOSEN;) {
        unsigned bit = (unsigned)(random_word(state) & 15);
        if (!(mask & (1u << bit))) {
            mask |= 1u << bit;
            selected[j++] = bit + 1;
        }
    }
}

/* All moduli here are small distinct primes. */
static unsigned inverse(uint64_t value, unsigned p)
{
    int64_t a = value % p, b = p, x = 1, y = 0;
    while (b) {
        int64_t q = a / b, r = a % b, t = x - q * y;
        a = b; b = r; x = y; y = t;
    }
    if (a != 1) abort();
    return (unsigned)(x < 0 ? x + p : x);
}

typedef struct {
    unsigned p, first, second, inverse;
} PrimeRoots;

typedef struct { uint64_t inverse[SSS_FB], limit[SSS_FB]; } TrialTable;

static void trial_init(TrialTable *table, const SssBase *b)
{
    for (unsigned i = 1; i < SSS_FB; ++i) {
        uint64_t p = b->p[i], inv = 1;
        for (unsigned k = 0; k < 6; ++k) inv *= 2 - p * inv;
        table->inverse[i] = inv;
        table->limit[i] = UINT64_MAX / p;
    }
}

static unsigned second_root(const SssBase *b, unsigned i)
{
    unsigned p = b->p[i];
    return (unsigned)((2 * (uint64_t)p - (2 * (b->ceil_root % p) + b->root[i]) % p) % p);
}

/* With y=ceil(sqrt(n))+base and x=base+m*t, the exact quotient
   f(x)/m = (y²-n)/m + t*(2y+m*t). This divides only once per progression. */
static Word candidate(const SssBase *b, const TrialTable *table, int64_t base, uint64_t m, int t, Signed constant,
                      const unsigned selected[SSS_CHOSEN], unsigned dropped, unsigned hits,
                      SssStats *stats, SssEmit emit, void *ctx)
{
    int64_t offset = (int64_t)((Signed)base + (Signed)m * t);
    Signed y = (Signed)b->ceil_root + base;
    Signed quotient = constant + (Signed)t * (2 * y + (Signed)m * t);
#ifdef SSS_TRACE
    sss_trace_candidate(offset, hits);
#else
    (void)hits;
#endif
    ++stats->candidates;
    if (!quotient) abort();  /* sss_base handles square n. */
    Word rest = (Word)(quotient < 0 ? -quotient : quotient);
    uint8_t exp[SSS_FB] = {0};
    for (unsigned j = 0; j < SSS_CHOSEN; ++j)
        if (selected[j] != dropped) exp[selected[j]] = 1;
    uint64_t low = (uint64_t)rest;
    unsigned twos = low ? (unsigned)__builtin_ctzll(low) : 64u + (unsigned)__builtin_ctzll((uint64_t)(rest >> 64));
    rest >>= twos;
    exp[0] = (uint8_t)twos;
    unsigned i = 1;
    while (rest > UINT64_MAX && i < SSS_FB) {
        unsigned p = b->p[i];
        while (rest % p == 0) { rest /= p; ++exp[i]; }
        ++i;
    }
    if (rest > UINT64_MAX) return 0;
    uint64_t z = (uint64_t)rest;
    for (; i < SSS_FB && z != 1; ++i) {
        unsigned p = b->p[i];
        /* Every prime < p that could divide f has already been removed:
           a divisor not in the base would make n a nonresidue modulo it.
           Below p² the residual is therefore prime. */
        if (z < (uint64_t)p * p) {
            if (z <= b->p[SSS_FB - 1]) {
                unsigned lo = i, hi = SSS_FB;
                while (lo < hi) {
                    unsigned mid = (lo + hi) / 2;
                    if (b->p[mid] < z) lo = mid + 1; else hi = mid;
                }
                if (lo < SSS_FB && b->p[lo] == z) { ++exp[lo]; z = 1; }
            }
            break;
        }
        /* In unsigned arithmetic q=z/p exactly when z*inv(p) lies in
           [0, floor((2^64-1)/p)]; in that interval p*q cannot wrap. */
        uint64_t q;
        while ((q = z * table->inverse[i]) <= table->limit[i]) {
            z = q;
            ++exp[i];
        }
    }
    if (z >= 128u * b->p[SSS_FB - 1]) return 0;
    if (z == 1) ++stats->full; else ++stats->partial;
    Signed lhs = (Signed)b->ceil_root + offset;
    Word source = lhs < 0 ? b->n - (Word)(-lhs) : (Word)lhs;
    return emit(ctx, source, quotient < 0, exp, (unsigned)z);
}

/* r was computed relative to the current CRT solution x and M. Moving
   from x to base=x-shift*m translates the progression roots by +shift. */
static Word progression(const SssBase *b, const TrialTable *table, const PrimeRoots roots[OUTER], unsigned mode,
                        uint64_t m, int64_t base, uint64_t shift, unsigned scale,
                        const unsigned selected[SSS_CHOSEN], unsigned dropped,
                        uint8_t *hits, SssStats *stats, SssEmit emit, void *ctx)
{
    ++stats->progressions;
    if (mode == 3) return sss_valuation_progression(b, m, base, stats, emit, ctx);
    int radius = mode == 2 ? WINDOW : (int)b->p[SSS_FB - 1];
    memset(hits, 0, (size_t)(2 * radius + 1));
    for (unsigned i = 0; i < OUTER; ++i) {
        unsigned p = roots[i].p;
        unsigned a[2] = {roots[i].first, roots[i].second};
        for (unsigned j = 0; j < 2; ++j) {
            unsigned r = (unsigned)(((uint64_t)scale * a[j] + shift) % p);
            if (mode == 2) {
                int t = (int)((r + WINDOW) % p) - WINDOW;
                for (; t <= WINDOW; t += (int)p) ++hits[t + radius];
            } else {
                ++hits[radius + (int)r];
                ++hits[radius + (int)r - (int)p];
            }
        }
    }
    Signed y = (Signed)b->ceil_root + base;
    Signed constant = (y * y - (Signed)b->n) / (Signed)m;
    for (int t = -radius; t <= radius; ++t) {
        if (hits[t + radius] >= 3) {
            Word d = candidate(b, table, base, m, t, constant, selected, dropped,
                               hits[t + radius], stats, emit, ctx);
            if (d) return d;
        }
    }
    return 0;
}

Word sss_generate(const SssBase *b, unsigned mode, unsigned draws,
                  SssStats *stats, SssEmit emit, void *ctx)
{
    if (mode > 3 || !emit) abort();
    uint64_t state = sss_draw_seed(b->n);
    unsigned maxp = b->p[SSS_FB - 1], radius = mode == 2 ? WINDOW : maxp;
    uint8_t *hits = mode == 3 ? NULL : malloc((size_t)2 * radius + 1);
    if (mode != 3 && !hits) abort();
    TrialTable table;
    if (mode != 3) trial_init(&table, b);
    unsigned other[SSS_FB];
    for (unsigned i = 1; i < SSS_FB; ++i) other[i] = second_root(b, i);
    Word found = 0;
    for (unsigned draw = 0; draw < draws && !found; ++draw) {
        unsigned selected[SSS_CHOSEN];
        sss_draw_next(&state, selected);
        ++stats->draws;
        Word product = 1;
        for (unsigned j = 0; j < SSS_CHOSEN; ++j) product *= b->p[selected[j]];
        /* This bound protects signed offsets and the signed 128-bit
           quadratic above on all three candidate interval conventions. */
        unsigned bound = maxp > WINDOW ? maxp : WINDOW;
        if (product > (Word)INT64_MAX / (bound + 2u)) continue;
        uint64_t M = (uint64_t)product, x = 0, delta[SSS_CHOSEN];
        for (unsigned j = 0; j < SSS_CHOSEN; ++j) {
            unsigned idx = selected[j], p = b->p[idx], u = b->root[idx];
            uint64_t part = M / p, w = part * inverse(part, p);
            x = (uint64_t)(((Word)x + (Word)w * u) % M);
            delta[j] = (uint64_t)((Word)w * (other[idx] - u) % M);
        }
        PrimeRoots roots[OUTER];
        if (mode != 3)
            for (unsigned j = 0; j < OUTER; ++j) {
                unsigned p = b->p[SSS_SMALL + 1 + j];
                roots[j].p = p;
                roots[j].inverse = inverse(M, p);
            }
        for (unsigned flip = 0; flip < SSS_CHOSEN && !found; ++flip) {
            x += delta[flip];
            if (x >= M) x -= M;
            if (mode != 3)
                for (unsigned j = 0; j < OUTER; ++j) {
                    unsigned idx = SSS_SMALL + 1 + j, p = roots[j].p;
                    unsigned xm = (unsigned)(x % p);
                    roots[j].first = (unsigned)((uint64_t)(p + b->root[idx] - xm) * roots[j].inverse % p);
                    roots[j].second = (unsigned)((uint64_t)(p + other[idx] - xm) * roots[j].inverse % p);
                }
            for (unsigned visit = 0; visit <= SSS_CHOSEN && !found; ++visit) {
                if (visit == flip + 1) continue;
                unsigned dropped = visit ? selected[visit - 1] : 0;
                unsigned scale = dropped ? b->p[dropped] : 1;
                uint64_t m = M / scale, shift = 0;
                int64_t base = (int64_t)x;
                if (mode != 0) {
                    shift = (x + m / 2) / m;
                    base -= (int64_t)(shift * m);
                }
#ifdef SSS_TRACE
                sss_trace_progression(draw, flip, dropped, selected, M, m, base);
#endif
                found = progression(b, &table, roots, mode, m, base, shift, scale, selected, dropped,
                                    hits, stats, emit, ctx);
            }
        }
    }
    free(hits);
    if (found && (found <= 1 || found >= b->n || b->n % found)) abort();
    return found;
}
