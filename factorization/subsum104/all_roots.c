/* Enumerate every shifted polynomial root for the selected subset products.
   Mode 4 takes cardinalities 4 and 3. Mode 5 continues to 2, 1 and 0.
   The existing valuation kernel owns the finite strip and exact relations. */
#include "subsum.h"
#include <flint/ulong_extras.h>

_Static_assert(SSS_CHOSEN == 4, "the two schedules are for four primes");
enum { MASKS = 1u << SSS_CHOSEN };

Word sss_visit_roots(const SssBase *b, const unsigned selected[SSS_CHOSEN],
                     unsigned mode, SssStats *stats, SssRootVisit visit, void *ctx)
{
    if ((mode != 4 && mode != 5) || !visit) abort();
    unsigned seen = 0, prime[SSS_CHOSEN], target[SSS_CHOSEN][2];
    for (unsigned j = 0; j < SSS_CHOSEN; ++j) {
        unsigned i = selected[j];
        if (!i || i > SSS_SMALL || (seen & (1u << i))) abort();
        seen |= 1u << i;
        unsigned p = prime[j] = b->p[i];
        unsigned low = target[j][0] = b->root[i];
        if (p < 3 || !(p & 1) || low >= p) abort();
        /* If x+s is a square root of n then -(x+s) is the other one. */
        uint64_t opposite = (2*(b->ceil_root % p) + low) % p;
        target[j][1] = opposite ? p - (unsigned)opposite : 0;
        if (target[j][1] <= low) abort();
    }
    int minimum = mode == 4 ? 3 : 0;
    for (int count = SSS_CHOSEN; count >= minimum; --count) {
        for (unsigned mask = 0; mask < MASKS; ++mask) {
            if (__builtin_popcount(mask) != count) continue;
            uint64_t roots[MASKS] = {0}, m = 1;
            unsigned size = 1;
            for (unsigned j = 0; j < SSS_CHOSEN; ++j) {
                if (!(mask & (1u << j))) continue;
                unsigned p = prime[j];
                Word next = (Word)m*p;
                if (next > UINT64_MAX) {
                    stats->capacity_drops += 1u << count;
                    size = 0;
                    break;
                }
                uint64_t inverse = n_invmod((ulong)(m % p), p);
                for (unsigned i = 0; i < size; ++i) {
                    uint64_t x = roots[i], residue = x % p;
                    for (unsigned side = 0; side < 2; ++side) {
                        uint64_t diff = (target[j][side] + (uint64_t)p - residue) % p;
                        uint64_t lift = (uint64_t)((Word)diff*inverse % p);
                        /* x<m, lift<p, hence x+m*lift < next. */
                        roots[i + side*size] = (uint64_t)(x + (Word)m*lift);
                    }
                }
                size *= 2;
                m = (uint64_t)next;
            }
            for (unsigned i = 0; i < size; ++i) {
                uint64_t x = roots[i];
                int64_t center = x > m/2 ? -(int64_t)(m - x) : (int64_t)x;
                ++stats->progressions;
                Word stop = visit(ctx, mask, m, center);
                if (stop) return stop;
            }
        }
    }
    return 0;
}

typedef struct {
    const SssBase *base;
    SssStats *stats;
    SssEmit emit;
    void *ctx;
} Collection;

static Word collect_strip(void *data, unsigned mask, uint64_t m, int64_t center)
{
    (void)mask;
    Collection *c = data;
    return sss_valuation_progression(c->base, m, center, c->stats, c->emit, c->ctx);
}

Word sss_all_roots(const SssBase *b, unsigned mode, unsigned draws, SssStats *stats,
                   SssEmit emit, void *ctx)
{
    if (!emit || (mode != 4 && mode != 5)) abort();
    uint64_t state = sss_draw_seed(b->n);
    Collection c = {b, stats, emit, ctx};
    for (unsigned i = 0; i < draws; ++i) {
        unsigned selected[SSS_CHOSEN];
        sss_draw_next(&state, selected);
        ++stats->draws;
        Word d = sss_visit_roots(b, selected, mode, stats, collect_strip, &c);
        if (d) {
            if (d <= 1 || d >= b->n || b->n % d) abort();
            return d;
        }
    }
    return 0;
}

#ifdef SSS_CHECK_ALL_ROOTS
/* Build with -DSSS_CHECK_ALL_ROOTS, search.c, valuation.c, -lflint -lgmp -lm.
   For the fixed fixture the largest product is only 3,705: independently scan
   every residue for every subset, then trial-divide every exact polynomial
   value at all 513 strip positions. Multiplicities are retained. */
#include <stdio.h>
#include <string.h>
enum { MOST_STRIPS = 81, WIDTH = 513 };
typedef struct { unsigned mask; uint64_t m; int64_t center; int seen; } Strip;
typedef struct {
    const SssBase *b;
    Strip strips[MOST_STRIPS];
    unsigned ns, ne;
    uint64_t sources[MOST_STRIPS*WIDTH];
} Check;

static Word check_strip(void *opaque, unsigned mask, uint64_t m, int64_t center)
{
    Check *c = opaque;
    for (unsigned i = 0; i < c->ns; ++i) {
        Strip *s = c->strips + i;
        if (mask == s->mask && m == s->m && center == s->center) {
            if (s->seen++) abort();
            return 0;
        }
    }
    abort();
}

static Word trial_relation(const SssBase *b, uint64_t source, int *negative, uint8_t exp[SSS_FB])
{
    Word y2 = (Word)source*source;
    *negative = y2 < b->n;
    Word f = *negative ? b->n - y2 : y2 - b->n;
    if (!f) abort();
    for (unsigned j = 0; j < SSS_FB; ++j) {
        unsigned p = b->p[j];
        exp[j] = 0;
        while (f % p == 0) { f /= p; ++exp[j]; }
    }
    return f;
}

static void note(Check *c, uint64_t source)
{
    if (c->ne >= MOST_STRIPS*WIDTH) abort();
    c->sources[c->ne++] = source;
}

static Word check_emit(void *opaque, Word source, int negative, const uint8_t exp[SSS_FB], unsigned large)
{
    Check *c = opaque;
    uint8_t expected[SSS_FB];
    int sign;
    if (source > UINT64_MAX || trial_relation(c->b, (uint64_t)source, &sign, expected) != large ||
        !large || large >= 128u*c->b->p[SSS_FB-1] || sign != negative || memcmp(exp, expected, SSS_FB))
        abort();
    note(c, (uint64_t)source);
    return 0;
}

static int source_order(const void *a, const void *b)
{
    uint64_t x = *(const uint64_t *)a, y = *(const uint64_t *)b;
    return (x > y) - (x < y);
}

int main(void)
{
    Word n = ((Word)214 << 64) | UINT64_C(11372865389177783877);
    SssBase b = {0};
    if (sss_base(&b, n)) abort();
    uint64_t state = sss_draw_seed(n);
    unsigned selected[SSS_CHOSEN], primes[] = {5, 19, 3, 13};
    sss_draw_next(&state, selected);
    for (unsigned j = 0; j < SSS_CHOSEN; ++j) if (b.p[selected[j]] != primes[j]) abort();
    for (unsigned mode = 4; mode <= 5; ++mode) {
        Check *expected = calloc(1, sizeof(*expected)), *actual = calloc(1, sizeof(*actual));
        if (!expected || !actual) abort();
        expected->b = actual->b = &b;
        for (unsigned mask = 0; mask < MASKS; ++mask) {
            uint64_t m = 1;
            unsigned count = 0;
            for (unsigned j = 0; j < SSS_CHOSEN; ++j)
                if (mask & (1u << j)) { m *= primes[j]; ++count; }
            if (mode == 4 && count < 3) continue;
            unsigned first = expected->ns;
            for (int64_t center = -(int64_t)(m/2); center <= (int64_t)(m/2); ++center) {
                uint64_t y = (uint64_t)((int64_t)b.ceil_root + center);
                if ((Word)y*y % m != n % m) continue;
                if (expected->ns >= MOST_STRIPS) abort();
                expected->strips[expected->ns++] = (Strip){mask,m,center,0};
                for (int t = -256; t <= 256; ++t) {
                    uint64_t x = (uint64_t)((int64_t)y + (int64_t)m*t);
                    uint8_t e[SSS_FB];
                    int neg;
                    if (trial_relation(&b, x, &neg, e) < 128u*b.p[SSS_FB-1]) note(expected, x);
                }
            }
            if (expected->ns - first != (1u << count)) abort();
        }
        SssStats census = {0}, run = {0};
        if (sss_visit_roots(&b, selected, mode, &census, check_strip, expected) ||
            sss_all_roots(&b, mode, 1, &run, check_emit, actual)) abort();
        for (unsigned i = 0; i < expected->ns; ++i) if (expected->strips[i].seen != 1) abort();
        if (expected->ns != (mode == 4 ? 48 : 81) || census.progressions != expected->ns ||
            run.draws != 1 || run.progressions != expected->ns || run.candidates != WIDTH*expected->ns ||
            run.capacity_drops || actual->ne != expected->ne || run.full + run.partial != actual->ne) abort();
        qsort(expected->sources, expected->ne, sizeof(uint64_t), source_order);
        qsort(actual->sources, actual->ne, sizeof(uint64_t), source_order);
        if (memcmp(expected->sources, actual->sources, expected->ne*sizeof(uint64_t))) abort();
        printf("mode %u: %u distinct progressions, %u candidate visits, %u exact relations\n",
               mode, expected->ns, WIDTH*expected->ns, actual->ne);
        free(actual);
        free(expected);
    }
    return 0;
}
#endif
