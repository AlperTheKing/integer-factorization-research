#include "subsum.h"
#define LIMB2_NO_VECTOR
#include "limb2.h"
#include <string.h>

enum { COLUMNS = SSS_FB + 1, SEEN = 8192, PARTIALS = 4096 };
_Static_assert(COLUMNS <= 128, "parity vector must fit in Word");

/* Invariant in Z/n: left² = right² * (-1)^sign * product(odd primes)
   times the large cofactor, if this row is an unmatched partial. Coordinates
   are Montgomery residues. The sign is column SSS_FB. */
typedef struct { Word odd, left, right; } Row;

struct SssRelations {
    monty128_t mont;
    Word n, one, prime[SSS_FB];
    Row basis[COLUMNS], partial[PARTIALS];
    Word source[SEEN];
    unsigned large[PARTIALS], used_source, used_partial;
    uint32_t generation, source_tag[SEEN], partial_tag[PARTIALS];
    SssStats *stats, unused_stats;
};

static Word unpack(const uint64_t x[2])
{
    return ((Word)x[1] << 64) | x[0];
}

static Word montgomery(SssRelations *r, Word x)
{
    if (x >= r->n) x %= r->n;
    uint64_t a[] = {(uint64_t)x, (uint64_t)(x >> 64)};
    to_monty128(&r->mont, a);
    return unpack(a);
}

static Word multiply(SssRelations *r, Word x, Word y)
{
    uint64_t a[] = {(uint64_t)x, (uint64_t)(x >> 64)};
    uint64_t b[] = {(uint64_t)y, (uint64_t)(y >> 64)}, c[2];
    mulmod128(a, b, c, &r->mont);
    return unpack(c);
}

static Word proper_gcd(Word n, Word x)
{
    Word a = n;
    while (x) { Word t = a % x; a = x; x = t; }
    return a > 1 && a < n ? a : 0;
}

static uint64_t hash(Word x)
{
    uint64_t v = (uint64_t)x ^ ((uint64_t)(x >> 64) * UINT64_C(0x9e3779b97f4a7c15));
    v = (v ^ (v >> 30)) * UINT64_C(0xbf58476d1ce4e5b9);
    v = (v ^ (v >> 27)) * UINT64_C(0x94d049bb133111eb);
    return v ^ (v >> 31);
}

SssRelations *sss_relations_new(void)
{
    return calloc(1, sizeof(SssRelations));
}

void sss_relations_free(SssRelations *r)
{
    free(r);
}

size_t sss_relations_bytes(void)
{
    return sizeof(SssRelations);
}

void sss_relations_reset(SssRelations *r, const SssBase *b, SssStats *stats)
{
    if (!r || b->n < 3 || !(b->n & 1) || b->n >> 104) abort();
    r->n = b->n;
    uint64_t limbs[] = {(uint64_t)b->n, (uint64_t)(b->n >> 64)};
    monty128_init(&r->mont, limbs);
    r->one = unpack(r->mont.one);
    r->stats = stats ? stats : &r->unused_stats;
    for (unsigned i = 0; i < SSS_FB; ++i)
        r->prime[i] = montgomery(r, b->p[i]);
    memset(r->basis, 0, sizeof(r->basis));
    r->used_source = r->used_partial = 0;
    if (!++r->generation) {
        memset(r->source_tag, 0, sizeof(r->source_tag));
        memset(r->partial_tag, 0, sizeof(r->partial_tag));
        r->generation = 1;
    }
}

/* Existing keys stay accessible at the 75% insertion cutoff. */
static int new_source(SssRelations *r, Word x)
{
    unsigned i = (unsigned)hash(x) & (SEEN - 1);
    while (r->source_tag[i] == r->generation) {
        if (r->source[i] == x) {
            ++r->stats->duplicates;
            return 0;
        }
        i = (i + 1) & (SEEN - 1);
    }
    if (r->used_source == 3 * SEEN / 4) {
        ++r->stats->capacity_drops;
        return 0;
    }
    r->source[i] = x;
    r->source_tag[i] = r->generation;
    ++r->used_source;
    return 1;
}

static unsigned first_bit(Word bits)
{
    return (uint64_t)bits ? (unsigned)__builtin_ctzll((uint64_t)bits)
                          : 64u + (unsigned)__builtin_ctzll((uint64_t)(bits >> 64));
}

static void combine(SssRelations *r, Row *a, const Row *b)
{
    /* Two odd copies of p become a factor p in the square root. A
       repeated sign contributes (-1)^2=1, with square root chosen as +1. */
    Word common = (a->odd & b->odd) & (((Word)1 << SSS_FB) - 1);
    a->odd ^= b->odd;
    a->left = multiply(r, a->left, b->left);
    a->right = multiply(r, a->right, b->right);
    while (common) {
        a->right = multiply(r, a->right, r->prime[first_bit(common)]);
        common &= common - 1;
    }
}

static int pair_partial(SssRelations *r, unsigned large, Row *row)
{
    unsigned i = (unsigned)hash(large) & (PARTIALS - 1);
    while (r->partial_tag[i] == r->generation) {
        if (r->large[i] == large) {
            /* Retain the first anchor: k distinct sources with this exact
               cofactor supply k-1 pairs. The cofactor need not be prime. */
            combine(r, row, &r->partial[i]);
            row->right = multiply(r, row->right, montgomery(r, large));
            ++r->stats->pairs;
            return 1;
        }
        i = (i + 1) & (PARTIALS - 1);
    }
    if (r->used_partial == 3 * PARTIALS / 4) {
        ++r->stats->capacity_drops;
        return 0;
    }
    r->partial[i] = *row;
    r->large[i] = large;
    r->partial_tag[i] = r->generation;
    ++r->used_partial;
    return 0;
}

Word sss_relation(void *context, Word source, int negative,
                  const uint8_t exp[SSS_FB], unsigned large)
{
    SssRelations *r = context;
    if (!r || !r->generation || (negative != 0 && negative != 1) || !large) abort();
    if (source >= r->n) source %= r->n;
    if (!new_source(r, source)) return 0;
    Row row = {(Word)negative << SSS_FB, montgomery(r, source), r->one};
    for (unsigned i = 0; i < SSS_FB; ++i) {
        if (exp[i] & 1) row.odd |= (Word)1 << i;
        unsigned half = exp[i] >> 1;
        Word power = r->prime[i];
        while (half) {
            if (half & 1) row.right = multiply(r, row.right, power);
            half >>= 1;
            if (half) power = multiply(r, power, power);
        }
    }
    if (large != 1 && !pair_partial(r, large, &row)) return 0;
    while (row.odd) {
        Row *pivot = &r->basis[first_bit(row.odd)];
        if (!pivot->odd) {
            *pivot = row;
            return 0;
        }
        combine(r, &row, pivot);
    }
    ++r->stats->dependencies;
    /* Reject a violated emitter invariant before claiming a square. GCDs
       can use Montgomery values directly: the common scale is a unit. */
    if (multiply(r, row.left, row.left) != multiply(r, row.right, row.right)) abort();
    Word diff = row.left >= row.right ? row.left - row.right : row.right - row.left;
    Word d = proper_gcd(r->n, diff);
    return d ? d : proper_gcd(r->n, row.left + row.right);
}
