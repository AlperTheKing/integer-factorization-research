/* Lucas traces on the norm-one torus; scalar double-limb Montgomery
   arithmetic from the same YAFU revision as the Edwards controls. */
#include "../batch104/experiment.h"
#define LIMB2_NO_VECTOR
#include "limb2.h"

typedef struct {
    monty128_t mont;
    Word n, one, two;
} Ring;

static Word unpack(const uint64_t limbs[2])
{
    return ((Word)limbs[1] << 64) | limbs[0];
}

static Word multiply(Ring *r, Word x, Word y)
{
    uint64_t a[2] = {(uint64_t)x, (uint64_t)(x >> 64)};
    uint64_t b[2] = {(uint64_t)y, (uint64_t)(y >> 64)}, z[2];
    mulmod128(a, b, z, &r->mont);
    return unpack(z);
}

static Word square(Ring *r, Word x)
{
    uint64_t a[2] = {(uint64_t)x, (uint64_t)(x >> 64)}, z[2];
    sqrmod128(a, z, &r->mont);
    return unpack(z);
}

static Word sub(const Ring *r, Word x, Word y)
{
    return x >= y ? x - y : r->n - (y - x);
}

static Word add(const Ring *r, Word x, Word y)
{
    Word sum = x + y;
    return sum >= r->n ? sum - r->n : sum;
}

static Word gcd_word(Word x, Word y)
{
    while (y) {
        Word rem = x % y;
        x = y;
        y = rem;
    }
    return x;
}

static Word trace_pair(Ring *r, Word x, Word index, Word *next)
{
    if (!index) {
        if (next) *next = x;
        return r->two;
    }
    uint64_t hi = (uint64_t)(index >> 64);
    int top = hi ? 127 - __builtin_clzll(hi) : 63 - __builtin_clzll((uint64_t)index);
    Word a = x, b = sub(r, square(r, x), r->two);
    for (int i = top - 1; i >= 0; --i) {
        Word odd = sub(r, multiply(r, a, b), x);
        if ((index >> i) & 1) {
            a = odd;
            b = sub(r, square(r, b), r->two);
        } else {
            a = sub(r, square(r, a), r->two);
            b = odd;
        }
    }
    if (next) *next = b;
    return a;
}

static Word trace(Ring *r, Word x, Word index)
{
    return trace_pair(r, x, index, NULL);
}

typedef struct { Word diff; int center, baby; } Term;

static Word check_block(Ring *r, Word x, const Term *terms, unsigned count, Word product)
{
    Word g = gcd_word(r->n, product);
    if (g < r->n) return g > 1 ? g : 0;
    for (unsigned i = 0; i < count; ++i) {
        g = gcd_word(r->n, terms[i].diff);
        if (g > 1 && g < r->n) return g;
        if (g == r->n && terms[i].diff == 0) {
            /* Different primes can match opposite signs in one trace
               collision. Test the two signs separately on this rare path. */
            int center = terms[i].center, baby = terms[i].baby;
            int idx[2] = {center - baby, center + baby};
            for (unsigned h = 0; h < 2; ++h) {
                g = gcd_word(r->n, sub(r, trace(r, x, (unsigned)abs(idx[h])), r->two));
                if (g > 1 && g < r->n) return g;
            }
        }
    }
    return 0;
}

/* Common seed, ladder, and ±2 order checks. Return 1 when stage two may run. */
static int stage_one(Ring *r, Word n, unsigned numerator, Word *x, Word *adjacent, Word *factor)
{
    *factor = 0;
    if (!(n % 7)) {
        if (n > 7) *factor = 7;
        return 0;
    }
    uint64_t digits[2] = {(uint64_t)n, (uint64_t)(n >> 64)};
    r->n = n;
    monty128_init(&r->mont, digits);
    r->one = unpack(r->mont.one);
    r->two = add(r, r->one, r->one);

    /* Compute (numerator/7)*R mod n using small exact integer arithmetic.
       Every value is below 12*n, hence fits in 128 bits on this domain. */
    Word a = r->one * numerator;
    while (a % 7) a += n;
    a /= 7;
    if (a >= n) a -= n;
    const Word m = ((Word)0x3d1f2c0 << 64) | UINT64_C(0x35c8f1736f93d040); /* lcm(1..64) */
    *x = trace_pair(r, a, m, adjacent);
    Word g = gcd_word(n, sub(r, *x, r->two));
    if (g > 1 && g < n) { *factor = g; return 0; }
    Word neg_two = n - r->two;
    g = gcd_word(n, sub(r, *x, neg_two));
    if (g > 1 && g < n) { *factor = g; return 0; }
    /* If x is globally +2 or -2, subsequent traces are scalars ±2.
       n is odd, so their differences reveal no proper divisor. */
    return *x != r->two && *x != neg_two;
}

typedef struct { Term terms[32]; Word product; unsigned used; } Block;
static const int offsets[4] = {1, 7, 11, 13};

static Word collect(Ring *r, Word x, Block *b, Word giant, int center,
                    const Word baby[4], const int baby_indices[4], int last)
{
    for (unsigned j = 0; j < 4; ++j) {
        Word diff = sub(r, giant, baby[j]);
        b->terms[b->used++] = (Term){diff, center, baby_indices[j]};
        b->product = multiply(r, b->product, diff);
    }
    if (b->used != 32 && !last) return 0;
    Word g = check_block(r, x, b->terms, b->used, b->product);
    b->product = r->one;
    b->used = 0;
    return g;
}

Word torus_split(Word n, unsigned numerator)
{
    if (n < 3 || !(n & 1) || n >> 104 || (numerator != 2 && numerator != 6)) abort();
    Ring r;
    Word x, g;
    if (!stage_one(&r, n, numerator, &x, NULL, &g)) return g;

    Word baby[4];
    for (unsigned j = 0; j < 4; ++j) baby[j] = trace(&r, x, offsets[j]);
    Word stride = trace(&r, x, 30);
    Word prev = stride, giant = sub(&r, square(&r, stride), r.two);
    Block b;
    b.used = 0;
    b.product = r.one;
    for (int k = 2; k <= 51; ++k) {
        g = collect(&r, x, &b, giant, 30 * k, baby, offsets, k == 51);
        if (g) return g;
        Word next = sub(&r, multiply(&r, giant, stride), prev);
        prev = giant;
        giant = next;
    }
    return 0;
}

/* Montgomery coordinates of c + d sqrt(-3), with c² + 3d² = 1. */
typedef struct { Word c, d; } Element;

static Element element_mul(Ring *r, Element a, Element b)
{
    Word cc = multiply(r, a.c, b.c), dd = multiply(r, a.d, b.d);
    Word mixed = multiply(r, add(r, a.c, a.d), add(r, b.c, b.d));
    return (Element){sub(r, cc, add(r, add(r, dd, dd), dd)), sub(r, sub(r, mixed, cc), dd)};
}

static Element element_square(Ring *r, Element a)
{
    Word cc = square(r, a.c), cd = multiply(r, a.c, a.d);
    return (Element){sub(r, add(r, cc, cc), r->one), add(r, cd, cd)};
}

/* The largest starting exponent is 4500, so 13 binary powers suffice. */
static Element element_pow(Ring *r, const Element powers[13], unsigned e)
{
    if (!e) return (Element){r->one, 0};
    Element a = powers[__builtin_ctz(e)];
    for (e &= e - 1; e; e &= e - 1) a = element_mul(r, a, powers[__builtin_ctz(e)]);
    return a;
}

Word torus_quadratic(Word n, int shift)
{
    if (n < 3 || !(n & 1) || n >> 104 || (shift != -2 && (shift < 0 || shift > 63))) abort();
    if (!(n % 3)) return n == 3 ? 0 : 3;
    Ring r;
    Word x, adjacent, g;
    if (!stage_one(&r, n, 2, &x, &adjacent, &g)) return g;

    /* Tr(E) = 2c = x, Tr(E*(1+4 sqrt(-3))/7) = (x - 24d)/7.
       Lift to an exact multiple of each unit before integer division. */
    Word c = (x + ((x & 1) ? n : 0)) / 2;
    Word d = sub(&r, x, (7 * adjacent) % n);
    while (d % 24) d += n;
    Element powers[13] = {{c, d / 24}};
    for (unsigned i = 1; i < 13; ++i) powers[i] = element_square(&r, powers[i - 1]);

    Word baby[4];
    int baby_indices[4];
    for (unsigned j = 0; j < 4; ++j) {
        baby_indices[j] = offsets[j] * offsets[j] - shift;
        /* The inverse is the conjugate and hence has the same trace. */
        Element value = element_pow(&r, powers, (unsigned)abs(baby_indices[j]));
        baby[j] = add(&r, value.c, value.c);
    }
    Element giant = element_pow(&r, powers, (unsigned)(3600 - shift));
    Element step = element_pow(&r, powers, 4500), growth = element_pow(&r, powers, 1800);
    Block b;
    b.used = 0;
    b.product = r.one;
    for (int k = 2; k <= 51; ++k) {
        int center = 30 * k;
        g = collect(&r, x, &b, add(&r, giant.c, giant.c), center * center - shift,
                    baby, baby_indices, k == 51);
        if (g) return g;
        if (k < 51) {
            giant = element_mul(&r, giant, step);
            step = element_mul(&r, step, growth);
        }
    }
    return 0;
}
