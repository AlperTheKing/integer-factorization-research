#ifndef CM104_INTERNAL_H
#define CM104_INTERNAL_H
/* Private scalar Kummer arithmetic. Points store Montgomery-scaled (X:Z). */
#include "../batch104/experiment.h"
#define LIMB2_NO_VECTOR
#include "limb2.h"

enum { BABIES = 4, FIRST_K = 2, LAST_K = 51, WIDE_LAST_K = 101,
       POINTS = BABIES + LAST_K - FIRST_K + 1, MAX_POINTS = BABIES + WIDE_LAST_K - FIRST_K + 1 };
typedef struct { monty128_t m; Word n, one; } Ring;
typedef struct { Word x, z; } Point;

static inline Word unpack(const uint64_t a[2])
{
    return ((Word)a[1] << 64) | a[0];
}

static inline void ring_init(Ring *r, Word n)
{
    uint64_t digits[2] = {(uint64_t)n, (uint64_t)(n >> 64)};
    monty128_init(&r->m, digits);
    r->n = n;
    r->one = unpack(r->m.one);
}

static inline Word stage_exponent(void)
{
    return ((Word)0x3d1f2c0 << 64) | UINT64_C(0x35c8f1736f93d040); /* lcm(1..64) */
}

static inline Word mul(Ring *r, Word x, Word y)
{
    uint64_t a[2] = {(uint64_t)x, (uint64_t)(x >> 64)};
    uint64_t b[2] = {(uint64_t)y, (uint64_t)(y >> 64)}, c[2];
    mulmod128(a, b, c, &r->m);
    return unpack(c);
}

static inline Word sqr(Ring *r, Word x)
{
    uint64_t a[2] = {(uint64_t)x, (uint64_t)(x >> 64)}, b[2];
    sqrmod128(a, b, &r->m);
    return unpack(b);
}

static inline Word add(const Ring *r, Word x, Word y)
{
    Word sum = x + y;
    return sum >= r->n ? sum - r->n : sum;
}

static inline Word sub(const Ring *r, Word x, Word y)
{
    return x >= y ? x - y : r->n - (y - x);
}

static inline Word gcd_word(Word x, Word y)
{
    while (y) { Word t = x % y; x = y; y = t; }
    return x;
}

/* All coordinates and gcd products are reduced, including possible zero. */
static inline Word proper_gcd(Word n, Word x)
{
    if (!x || x == 1) return 0;
    Word d = gcd_word(n, x);
    return d > 1 && d < n ? d : 0;
}

static inline Point dbl(Ring *r, Point p)
{
    Word aa = sqr(r, add(r, p.x, p.z)), bb = sqr(r, sub(r, p.x, p.z));
    Word e = sub(r, aa, bb), half = (e + ((e & 1) ? r->n : 0)) >> 1;
    /* A24 = (A+2)/4 = 1/2 in Z/n. */
    return (Point){mul(r, aa, bb), mul(r, e, add(r, bb, half))};
}

/* Sum of p and q, supplied with their known difference. The initial
   affine P=(2:1) or (3:1) admits two constant-coordinate products. */
static inline Point dadd(Ring *r, Point p, Point q, Point difference, unsigned initial_x)
{
    Word da = mul(r, sub(r, q.x, q.z), add(r, p.x, p.z));
    Word cb = mul(r, add(r, q.x, q.z), sub(r, p.x, p.z));
    Word x = sqr(r, add(r, da, cb)), z = sqr(r, sub(r, da, cb));
    if (initial_x) {
        Word twice = add(r, z, z);
        return (Point){x, initial_x == 2 ? twice : add(r, twice, z)};
    }
    return (Point){mul(r, difference.z, x), mul(r, difference.x, z)};
}

/* Kummer formulas for B*y²=x³+8x²+8x. The x-line is independent of B. */
static inline Word times_eight(Ring *r, Word x)
{
    x = add(r, x, x);
    x = add(r, x, x);
    return add(r, x, x);
}

static inline Point dbl8(Ring *r, Point p)
{
    Word xx = sqr(r, p.x), zz8 = times_eight(r, sqr(r, p.z)), xz = mul(r, p.x, p.z);
    Word sum = add(r, add(r, xx, zz8), times_eight(r, xz));
    Word z = mul(r, xz, sum);
    z = add(r, z, z);
    return (Point){sqr(r, sub(r, xx, zz8)), add(r, z, z)};
}

static inline Point dadd8(Ring *r, Point p, Point q, Point difference, unsigned initial_x)
{
    Word xx = mul(r, p.x, q.x), zz8 = times_eight(r, mul(r, p.z, q.z));
    Word x = sqr(r, sub(r, xx, zz8));
    Word z = sqr(r, sub(r, mul(r, p.x, q.z), mul(r, q.x, p.z)));
    if (initial_x) {
        Word twice = add(r, z, z);
        return (Point){x, initial_x == 2 ? twice : add(r, twice, z)};
    }
    return (Point){mul(r, difference.z, x), mul(r, difference.x, z)};
}

static inline Point ladder_pair(Ring *r, Point p, Word index, unsigned initial_x, int minus_two, Point *adjacent)
{
    if (!index) { if (adjacent) *adjacent = p; return (Point){r->one, 0}; }
    if (index == 1) {
        if (adjacent) *adjacent = minus_two ? dbl8(r, p) : dbl(r, p);
        return p;
    }
    uint64_t hi = (uint64_t)(index >> 64);
    int top = hi ? 127 - __builtin_clzll(hi) : 63 - __builtin_clzll((uint64_t)index);
    Point a = p, b = minus_two ? dbl8(r, p) : dbl(r, p);
    for (int i = top - 1; i >= 0; --i) {
        Point odd = minus_two ? dadd8(r, a, b, p, initial_x) : dadd(r, a, b, p, initial_x);
        if ((index >> i) & 1) { a = odd; b = minus_two ? dbl8(r, b) : dbl(r, b); }
        else { a = minus_two ? dbl8(r, a) : dbl(r, a); b = odd; }
    }
    if (adjacent) *adjacent = b;
    return a;
}

static inline Point ladder_curve(Ring *r, Point p, Word index, unsigned initial_x, int minus_two)
{
    return ladder_pair(r, p, index, initial_x, minus_two, NULL);
}

static inline Point ladder(Ring *r, Point p, Word index, unsigned initial_x)
{
    return ladder_curve(r, p, index, initial_x, 0);
}

/* If some prime sees O or (0,0), its Z or X supplies a factor. When
   the entire modulus sees O or (0,0), don't use it as an add difference. */
static inline Word exceptional_factor(const Ring *r, Point p)
{
    Word d = proper_gcd(r->n, p.z);
    return d ? d : proper_gcd(r->n, p.x);
}

static inline Word inverse(Ring *r, Word product)
{
    mpz_t z, n;
    mpz_inits(z, n, NULL);
    word_to_mpz(z, mul(r, product, 1));
    word_to_mpz(n, r->n);
    if (!mpz_invert(z, z, n)) abort();  /* The product gcd was one. */
    Word value = word_from_mpz(z);
    mpz_clears(z, n, NULL);
    uint64_t a[2] = {(uint64_t)value, (uint64_t)(value >> 64)};
    to_monty128(&r->m, a);
    return unpack(a);
}

/* A zero denominator everywhere is excluded. In particular (0:0)
   does not yield an affine abscissa or an input to modular inversion. */
static inline Word normalize(Ring *r, const Point *points, Word *affine, unsigned count)
{
    Word prefix[MAX_POINTS], product = r->one;
    for (unsigned i = 0; i < count; ++i) {
        prefix[i] = product;
        if (points[i].z) product = mul(r, product, points[i].z);
        else {
            Word d = proper_gcd(r->n, points[i].x);
            if (d) return d;
        }
    }
    Word g = gcd_word(r->n, product);
    if (g != 1) {
        if (g < r->n) return g;
        /* Nonzero reduced Z is either a unit or has a proper gcd. A
           saturated product can combine several different bad primes. */
        for (unsigned i = 0; i < count; ++i) {
            Word d = proper_gcd(r->n, points[i].z);
            if (d) return d;
        }
        abort();
    }
    Word inv = inverse(r, product);
    for (unsigned i = count; i-- > 0;) {
        if (!points[i].z) continue;
        affine[i] = mul(r, points[i].x, mul(r, inv, prefix[i]));
        inv = mul(r, inv, points[i].z);
    }
    return 0;
}

/* All array accesses come from a fixed block of at most 8 giants and
   4 babies. Recompute individual signs only when the batch hits. */
static inline Word compare_block(Ring *r, const Point p[POINTS], const Word x[POINTS],
                          const Word keys[POINTS], unsigned start, unsigned end,
                          int folded, int *event)
{
    Word prod = r->one;
    for (unsigned i = start; i < end; ++i) if (p[i].z)
        for (unsigned j = 0; j < BABIES; ++j) if (p[j].z)
            prod = mul(r, prod, sub(r, keys[i], keys[j]));
    Word g = gcd_word(r->n, prod);
    if (g == 1) return 0;
    if (!folded && g < r->n) { *event = 3; return g; }
    for (int sign = 0; sign <= folded; ++sign) {
        for (unsigned i = start; i < end; ++i) if (p[i].z) {
            for (unsigned j = 0; j < BABIES; ++j) if (p[j].z) {
                Word d = proper_gcd(r->n, sign ? add(r, x[i], x[j]) : sub(r, x[i], x[j]));
                if (d) { *event = 3 + sign; return d; }
            }
        }
    }
    return 0;
}

#endif
