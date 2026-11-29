/* Exact smooth and one-large-cofactor relations on an SSS arithmetic progression. */
#include "subsum.h"

enum { RADIUS = 256, STRIP = 2 * RADIUS + 1 };
typedef __int128 Signed;

static unsigned residue(Signed value, unsigned p)
{
    int r = (int)(value % p);
    return r < 0 ? (unsigned)(r + (int)p) : (unsigned)r;
}

static unsigned inverse(unsigned value, unsigned p)
{
    int a = (int)p, b = (int)value, x = 0, y = 1;
    while (b) {
        int q = a / b;
        int next = a - q*b, next_x = x - q*y;
        a = b; b = next; x = y; y = next_x;
    }
    if (a != 1) abort();
    return (unsigned)(x < 0 ? x + (int)p : x);
}

static unsigned trailing(Word value)
{
    uint64_t lo = (uint64_t)value;
    return lo ? (unsigned)__builtin_ctzll(lo) : 64u + (unsigned)__builtin_ctzll((uint64_t)(value >> 64));
}

/* If p divides the original integer then multiplication by p^-1 modulo
   2^128 gives the exact quotient. Otherwise the modular result exceeds
   floor((2^128-1)/p), since its ordinary product by p must wrap. */
typedef struct { Word inverse, limit; } Divider;

static Divider divider(unsigned p)
{
    Word x = p;
    /* Every odd p satisfies p²=1 mod 8; six steps give at least 192 bits. */
    for (unsigned j = 0; j < 6; ++j) x *= 2 - p*x;
    return (Divider){x, ~(Word)0 / p};
}

static void mark(Word *remaining, Word *support, unsigned first,
                 unsigned p, unsigned prime_id, Divider d)
{
    Word bit = (Word)1 << prime_id;
    for (unsigned i = first; i < STRIP; i += p) {
        Word v = remaining[i];
        if (!v) continue;
        support[i] |= bit;
        if (p == 2) {
            remaining[i] = v >> trailing(v);
        } else {
            do { v *= d.inverse; } while (v * d.inverse <= d.limit);
            remaining[i] = v;
        }
    }
}

Word sss_valuation_progression(const SssBase *b, uint64_t m, int64_t center,
                              SssStats *stats, SssEmit emit, void *ctx)
{
    if (!m || b->n < 3 || b->n >> 104 || 2*(Signed)center > (Signed)m ||
        2*(Signed)center < -(Signed)m) abort();
    /* Keep all endpoint squares below 2^126, including on abnormal inputs. */
    if (m > (((uint64_t)1 << 62) - b->ceil_root) / (RADIUS + 1)) {
        ++stats->capacity_drops;
        return 0;
    }
    Signed left = (Signed)b->ceil_root + center - (Signed)RADIUS*m;
    Signed f = left * left - (Signed)b->n;
    if (f % (Signed)m) abort();
    Signed q0 = f / (Signed)m, q = q0, difference = 2*left + m;
    Word original[STRIP], remaining[STRIP], support[STRIP] = {0};
    uint8_t negative[STRIP], m_exp[SSS_FB] = {0};
    uint64_t smooth_m = m;
    for (unsigned i = 0; i < STRIP; ++i) {
        negative[i] = q < 0;
        original[i] = remaining[i] = (Word)(q < 0 ? -q : q);
        q += difference;
        difference += 2*(Signed)m;
    }
    Divider divisors[SSS_FB];
    for (unsigned j = 0; j < SSS_FB; ++j) {
        unsigned p = b->p[j];
        if (!p || (j == 0 && p != 2)) abort();
        unsigned mod_m = (unsigned)(m % p);
        while (smooth_m % p == 0) { ++m_exp[j]; smooth_m /= p; }
        Divider d = p == 2 ? (Divider){0, 0} : divider(p);
        divisors[j] = d;
        if (!mod_m) {
            /* Q(i) reduces to q0 + 2*left*i when p divides the step. */
            unsigned slope = residue(2*left, p);
            if (!slope) abort(); /* the schedule uses odd p coprime to n */
            unsigned root = (uint64_t)(p - residue(q0, p)) * inverse(slope, p) % p;
            mark(remaining, support, root, p, j, d);
        } else if (p == 2) {
            mark(remaining, support, (unsigned)((1 ^ (Word)left) & 1), p, j, d);
        } else {
            unsigned inv_m = inverse(mod_m, p);
            unsigned shift = residue(left - (Signed)b->ceil_root, p);
            unsigned other = (unsigned)((2*(b->ceil_root % p) + b->root[j]) % p);
            unsigned roots[] = {b->root[j], other ? p - other : 0};
            for (unsigned side = 0; side < 2; ++side) {
                unsigned root = (uint64_t)(roots[side] + p - shift) * inv_m % p;
                mark(remaining, support, root, p, j, d);
            }
        }
    }
    if (smooth_m != 1) abort();
    stats->candidates += STRIP;
    for (unsigned i = 0; i < STRIP; ++i) {
        if (!remaining[i] || remaining[i] >= 128u*b->p[SSS_FB-1]) continue;
        uint8_t exp[SSS_FB];
        for (unsigned j = 0; j < SSS_FB; ++j) exp[j] = m_exp[j];
        Word v = original[i], bits = support[i];
        while (bits) {
            unsigned j = trailing(bits);
            bits &= bits - 1;
            if (!j) {
                unsigned count = trailing(v);
                exp[0] += count;
                v >>= count;
            } else {
                Divider d = divisors[j];
                do { ++exp[j]; v *= d.inverse; } while (v * d.inverse <= d.limit);
            }
        }
        if (v != remaining[i]) abort();
        if (v == 1) ++stats->full;
        else ++stats->partial;
        Signed source = left + (Signed)m*i;
        Word x = (Word)(source < 0 ? -source : source);
        if (x >= b->n) x %= b->n;
        if (source < 0 && x) x = b->n - x;
        Word divisor = emit(ctx, x, negative[i], exp, (unsigned)v);
        if (divisor) return divisor;
    }
    return 0;
}
