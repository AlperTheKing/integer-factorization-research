#include "stage.h"

#include <math.h>
#include <stdlib.h>
#include <string.h>

enum { N_PRIMES = 54, MAX_STEPS = 65536 };
typedef struct { unsigned p; uint64_t inverse, quotient_limit; } Trial;
static const Trial trials[N_PRIMES] = {
    {2, UINT64_C(0x0), UINT64_C(0x7fffffffffffffff)},
    {3, UINT64_C(0xaaaaaaaaaaaaaaab), UINT64_C(0x5555555555555555)},
    {5, UINT64_C(0xcccccccccccccccd), UINT64_C(0x3333333333333333)},
    {7, UINT64_C(0x6db6db6db6db6db7), UINT64_C(0x2492492492492492)},
    {11, UINT64_C(0x2e8ba2e8ba2e8ba3), UINT64_C(0x1745d1745d1745d1)},
    {13, UINT64_C(0x4ec4ec4ec4ec4ec5), UINT64_C(0x13b13b13b13b13b1)},
    {17, UINT64_C(0xf0f0f0f0f0f0f0f1), UINT64_C(0xf0f0f0f0f0f0f0f)},
    {19, UINT64_C(0x86bca1af286bca1b), UINT64_C(0xd79435e50d79435)},
    {23, UINT64_C(0xd37a6f4de9bd37a7), UINT64_C(0xb21642c8590b216)},
    {29, UINT64_C(0x34f72c234f72c235), UINT64_C(0x8d3dcb08d3dcb08)},
    {31, UINT64_C(0xef7bdef7bdef7bdf), UINT64_C(0x842108421084210)},
    {37, UINT64_C(0x14c1bacf914c1bad), UINT64_C(0x6eb3e45306eb3e4)},
    {41, UINT64_C(0x8f9c18f9c18f9c19), UINT64_C(0x63e7063e7063e70)},
    {43, UINT64_C(0x82fa0be82fa0be83), UINT64_C(0x5f417d05f417d05)},
    {47, UINT64_C(0x51b3bea3677d46cf), UINT64_C(0x572620ae4c415c9)},
    {53, UINT64_C(0x21cfb2b78c13521d), UINT64_C(0x4d4873ecade304d)},
    {59, UINT64_C(0xcbeea4e1a08ad8f3), UINT64_C(0x456c797dd49c341)},
    {61, UINT64_C(0x4fbcda3ac10c9715), UINT64_C(0x4325c53ef368eb0)},
    {67, UINT64_C(0xf0b7672a07a44c6b), UINT64_C(0x3d226357e16ece5)},
    {71, UINT64_C(0x193d4bb7e327a977), UINT64_C(0x39b0ad12073615a)},
    {73, UINT64_C(0x7e3f1f8fc7e3f1f9), UINT64_C(0x381c0e070381c0e)},
    {79, UINT64_C(0x9b8b577e613716af), UINT64_C(0x33d91d2a2067b23)},
    {83, UINT64_C(0xa3784a062b2e43db), UINT64_C(0x3159721ed7e7534)},
    {89, UINT64_C(0xf47e8fd1fa3f47e9), UINT64_C(0x2e05c0b81702e05)},
    {97, UINT64_C(0xa3a0fd5c5f02a3a1), UINT64_C(0x2a3a0fd5c5f02a3)},
    {101, UINT64_C(0x3a4c0a237c32b16d), UINT64_C(0x288df0cac5b3f5d)},
    {103, UINT64_C(0xdab7ec1dd3431b57), UINT64_C(0x27c45979c95204f)},
    {107, UINT64_C(0x77a04c8f8d28ac43), UINT64_C(0x2647c69456217ec)},
    {109, UINT64_C(0xa6c0964fda6c0965), UINT64_C(0x2593f69b02593f6)},
    {113, UINT64_C(0x90fdbc090fdbc091), UINT64_C(0x243f6f0243f6f02)},
    {127, UINT64_C(0x7efdfbf7efdfbf7f), UINT64_C(0x204081020408102)},
    {131, UINT64_C(0x3e88cb3c9484e2b), UINT64_C(0x1f44659e4a42715)},
    {137, UINT64_C(0xe21a291c077975b9), UINT64_C(0x1de5d6e3f8868a4)},
    {139, UINT64_C(0x3aef6ca970586723), UINT64_C(0x1d77b654b82c339)},
    {149, UINT64_C(0xdf5b0f768ce2cabd), UINT64_C(0x1b7d6c3dda338b2)},
    {151, UINT64_C(0x6fe4dfc9bf937f27), UINT64_C(0x1b2036406c80d90)},
    {157, UINT64_C(0x5b4fe5e92c0685b5), UINT64_C(0x1a16d3f97a4b01a)},
    {163, UINT64_C(0x1f693a1c451ab30b), UINT64_C(0x1920fb49d0e228d)},
    {167, UINT64_C(0x8d07aa27db35a717), UINT64_C(0x1886e5f0abb0499)},
    {173, UINT64_C(0x882383b30d516325), UINT64_C(0x17ad2208e0ecc35)},
    {179, UINT64_C(0xed6866f8d962ae7b), UINT64_C(0x16e1f76b4337c6c)},
    {181, UINT64_C(0x3454dca410f8ed9d), UINT64_C(0x16a13cd15372904)},
    {191, UINT64_C(0x1d7ca632ee936f3f), UINT64_C(0x1571ed3c506b39a)},
    {193, UINT64_C(0x70bf015390948f41), UINT64_C(0x15390948f40feac)},
    {197, UINT64_C(0xc96bdb9d3d137e0d), UINT64_C(0x14cab88725af6e7)},
    {199, UINT64_C(0x2697cc8aef46c0f7), UINT64_C(0x149539e3b2d066e)},
    {211, UINT64_C(0xc0e8f2a76e68575b), UINT64_C(0x13698df3de07479)},
    {223, UINT64_C(0x687763dfdb43bb1f), UINT64_C(0x125e22708092f11)},
    {227, UINT64_C(0x1b10ea929ba144cb), UINT64_C(0x120b470c67c0d88)},
    {229, UINT64_C(0x1d10c4c0478bbced), UINT64_C(0x11e2ef3b3fb8744)},
    {233, UINT64_C(0x63fb9aeb1fdcd759), UINT64_C(0x119453808ca29c0)},
    {239, UINT64_C(0x64afaa4f437b2e0f), UINT64_C(0x112358e75d30336)},
    {241, UINT64_C(0xf010fef010fef011), UINT64_C(0x10fef010fef010f)},
    {251, UINT64_C(0x28cbfbeb9a020a33), UINT64_C(0x105197f7d734041)},
};

/* A row represents x^2 = y^2 * sign * product of odd-exponent primes
   (times the key for unmatched partials). x and y are Montgomery residues. */
typedef struct { CfWord x, y; uint64_t odd; unsigned ancestry; } Row;
typedef struct { Row row; unsigned key; } Slot;
typedef struct {
    Row basis[64];
    Slot *table;
    unsigned size, used;
} Collector;
typedef struct {
    CfWord n, one, r2, primes[N_PRIMES];
    uint64_t negative_inverse;
    unsigned count, large_bound;
    CfStats *stats;
} Context;

typedef struct {
    uint64_t s, p, q, old_q;
    CfWord current, previous;
    unsigned index;
} Stream;

static CfWord gcd_proper(CfWord n, CfWord x)
{
    CfWord a = n;
    while (x) {
        CfWord t = a % x;
        a = x;
        x = t;
    }
    return a > 1 && a < n ? a : 0;
}

static CfWord addmod(CfWord a, CfWord b, CfWord n)
{
    CfWord sum = a + b;  /* both < n < 2^104 */
    return sum >= n ? sum - n : sum;
}

/* Two radix-2^64 Montgomery steps. The high half of n is under 2^40:
   all additions to high fit comfortably in a 128-bit accumulator. */
static CfWord mont(const Context *c, CfWord x, CfWord y)
{
    CfWord t = 0;
    uint64_t nl = (uint64_t)c->n;
    uint64_t nh = (uint64_t)(c->n >> 64);
    for (unsigned j = 0; j < 2; ++j) {
        uint64_t limb = (uint64_t)y;
        CfWord low = (CfWord)(uint64_t)x * limb + (uint64_t)t;
        CfWord high = (x >> 64) * limb + (low >> 64) + (t >> 64);
        uint64_t m = (uint64_t)low * c->negative_inverse;
        CfWord carry = ((CfWord)m * nl + (uint64_t)low) >> 64;
        t = high + (CfWord)m * nh + carry;
        y >>= 64;
    }
    return t >= c->n ? t - c->n : t;
}

static CfWord residue(const Context *c, CfWord x)
{
    if (x >= c->n) x %= c->n;
    return mont(c, x, c->r2);
}

static void init_context(Context *c, CfWord n, unsigned bound, CfStats *stats)
{
    uint64_t nl = (uint64_t)n;
    uint64_t inv = 1;
    for (unsigned j = 0; j < 6; ++j) inv *= 2 - nl * inv;
    c->negative_inverse = -inv;
    c->n = n;
    c->stats = stats;
    c->large_bound = bound * bound;
    c->one = ((CfWord)0 - n) % n;
    c->r2 = c->one;
    for (unsigned j = 0; j < 128; ++j) c->r2 = addmod(c->r2, c->r2, n);
    c->count = 0;
    while (c->count < N_PRIMES && trials[c->count].p <= bound) {
        c->primes[c->count] = residue(c, trials[c->count].p);
        ++c->count;
    }
}

static void choose_multipliers(CfWord n, unsigned k[2])
{
    static const unsigned candidates[] = {1,3,5,7,11,13,17,19,23,29,31};
    static const int penalty[] = {0,141,206,249,307,328,363,377,401,431,440};
    static const unsigned p[] = {3,5,7,11,13,17,19,23,29,31};
    static const unsigned split[] = {281,206,166,123,109,91,84,73,62,59};
    static const unsigned ramified[] = {94,82,71,56,51,43,40,35,30,28};
    static const unsigned qr[] = {0x2,0x12,0x16,0x23a,0x161a,0x1a316,0x30af2,
                                  0x5335e,0x13d122f2,0x121d47b6};
    unsigned residues[10];
    for (unsigned j = 0; j < 10; ++j) residues[j] = (unsigned)(n % p[j]);
    int first = -10000, second = -10000;
    for (unsigned i = 0; i < sizeof(candidates)/sizeof(*candidates); ++i) {
        unsigned m = candidates[i], at2 = ((unsigned)n * m) & 7;
        int score = (at2 == 1 ? 355 : at2 == 5 ? 177 : 89) - penalty[i];
        for (unsigned j = 0; j < 10; ++j) {
            unsigned z = m * residues[j] % p[j];
            if (!z) score += ramified[j];
            else if ((qr[j] >> z) & 1) score += split[j];
        }
        if (score > first) {
            second = first;
            k[1] = k[0];
            first = score;
            k[0] = m;
        } else if (score > second) {
            second = score;
            k[1] = m;
        }
    }
}

static uint64_t root_floor(CfWord x)
{
    uint64_t r = (uint64_t)sqrt((double)x);
    while ((CfWord)r * r > x) --r;
    while ((CfWord)(r+1) * (r+1) <= x) ++r;
    return r;
}

static CfWord start_stream(Stream *s, CfWord n, unsigned k)
{
    CfWord d = n * k;
    uint64_t root = root_floor(d);
    s->s = s->p = root;
    s->q = (uint64_t)(d - (CfWord)root * root);
    s->old_q = 1;
    s->current = root % n;
    s->previous = 1;
    s->index = 0;
    if (k > 1 && n % k == 0 && n > k) return k;
    return s->q ? 0 : gcd_proper(n, root);
}

static void advance(const Context *c, Stream *s)
{
    uint64_t a = (s->s + s->p) / s->q;
    uint64_t next_p = a * s->q - s->p;
    /* Standard complete-quotient recurrence with the exact division removed:
       (D-next_p^2)/q = old_q + a*(p-next_p). */
    uint64_t next_q = s->p >= next_p ? s->old_q + a * (s->p - next_p)
                                      : s->old_q - a * (next_p - s->p);
    CfWord x;
    if (a == 1) x = addmod(s->current, s->previous, c->n);
    else if (a == 2) x = addmod(addmod(s->current, s->current, c->n), s->previous, c->n);
    else if (a < (1u << 24)) x = (s->current * a + s->previous) % c->n;
    else x = addmod(mont(c, s->current, residue(c,a)), s->previous, c->n);
    s->previous = s->current;
    s->current = x;
    s->p = next_p;
    s->old_q = s->q;
    s->q = next_q;
    ++s->index;
}

static void combine(const Context *c, Row *a, const Row *b)
{
    uint64_t common = a->odd & b->odd & ~(UINT64_C(1) << 63);
    a->odd ^= b->odd;
    a->ancestry |= b->ancestry;
    a->x = mont(c, a->x, b->x);
    a->y = mont(c, a->y, b->y);
    while (common) {
        unsigned bit = (unsigned)__builtin_ctzll(common);
        a->y = mont(c, a->y, c->primes[bit]);
        common &= common - 1;
    }
}

static Slot *find_slot(Slot *table, unsigned size, unsigned key)
{
    unsigned index = (key * UINT32_C(2654435761) >> 8) & (size - 1);
    while (table[index].key && table[index].key != key)
        index = (index + 1) & (size - 1);
    return &table[index];
}

static void grow(Collector *r)
{
    unsigned size = r->size ? r->size * 2 : 32;
    Slot *new_table = calloc(size, sizeof(*new_table));
    if (!new_table) abort();
    for (unsigned j = 0; j < r->size; ++j)
        if (r->table[j].key)
            *find_slot(new_table, size, r->table[j].key) = r->table[j];
    free(r->table);
    r->table = new_table;
    r->size = size;
}

static int pair_partial(Context *c, Collector *r, unsigned key, Row *row)
{
    if (!r->size || 4*r->used >= 3*r->size) grow(r);
    Slot *slot = find_slot(r->table, r->size, key);
    if (!slot->key) {
        slot->key = key;
        slot->row = *row;
        ++r->used;
        return 0;
    }
    if (row->ancestry != slot->row.ancestry) ++c->stats->cross_pairs;
    combine(c, row, &slot->row);
    row->y = mont(c, row->y, residue(c, key));
    ++c->stats->paired;
    return 1;
}

static CfWord collect(Context *c, Collector *rows, CfWord x,
                      uint64_t magnitude, int negative, unsigned stream)
{
    uint64_t rem = magnitude, square_root = 1;
    uint64_t mask = (uint64_t)negative << 63;
    unsigned e2 = (unsigned)__builtin_ctzll(rem);
    rem >>= e2;
    mask |= e2 & 1;
    square_root <<= e2/2;
    for (unsigned i = 1; i < c->count && rem != 1; ++i) {
        uint64_t div = rem * trials[i].inverse;
        if (div <= trials[i].quotient_limit) {
            unsigned exponent = 0;
            do {
                rem = div;
                ++exponent;
                div = rem * trials[i].inverse;
            } while (div <= trials[i].quotient_limit);
            if (exponent & 1) mask |= UINT64_C(1) << i;
            while (exponent >= 2) {
                square_root *= trials[i].p;
                exponent -= 2;
            }
        }
    }
    if (rem > c->large_bound) return 0;
    Row row = {residue(c, x), residue(c, square_root), mask, 1u << stream};
    if (rem > 1) {
        ++c->stats->partials;
        if (!pair_partial(c, rows, (unsigned)rem, &row)) return 0;
    } else ++c->stats->smooth;
    while (row.odd) {
        unsigned pivot = (unsigned)__builtin_ctzll(row.odd);
        if (!rows->basis[pivot].odd) {
            rows->basis[pivot] = row;
            return 0;
        }
        combine(c, &row, &rows->basis[pivot]);
    }
    ++c->stats->dependencies;
    if (row.ancestry == 3) ++c->stats->cross_dependencies;
    if (mont(c, row.x, row.x) != mont(c, row.y, row.y)) abort();
    CfWord diff = row.x >= row.y ? row.x - row.y : row.y - row.x;
    CfWord d = gcd_proper(c->n, diff);
    return d ? d : gcd_proper(c->n, row.x + row.y);
}

CfWord cf_split(CfWord n, unsigned prime_bound, unsigned total_steps,
                unsigned mode, CfStats *stats)
{
    CfStats discard;
    if (!stats) stats = &discard;
    *stats = (CfStats){0};
    if (n < 3 || n >> 104 || prime_bound < 31 || prime_bound > 251 ||
        total_steps > MAX_STEPS || mode > CF_SHARED || !total_steps) return 0;
    if (!(n & 1)) return 2;
    Context ctx;
    init_context(&ctx, n, prime_bound, stats);
    choose_multipliers(n, stats->k);
    unsigned count = mode == CF_SINGLE ? 1 : 2;
    Stream stream[2];
    for (unsigned i = 0; i < count; ++i) {
        CfWord d = start_stream(&stream[i], n, stats->k[i]);
        if (d) return d;
        if (!stream[i].q) return 0;
    }
    Collector rows[2] = {0};
    CfWord factor = 0;
    for (unsigned j = 0; j < total_steps; ++j) {
        unsigned i = count == 1 ? 0 : j & 1;
        Stream *s = &stream[i];
        ++stats->steps;
        factor = collect(&ctx, &rows[mode == CF_ISOLATED ? i : 0], s->current,
                         s->q, !(s->index & 1), i);
        if (factor) break;
        advance(&ctx, s);
    }
    for (unsigned i = 0; i < count; ++i) free(rows[i].table);
    return factor;
}
