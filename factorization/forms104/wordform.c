/* Classical composition of positive forms, specialized to |D| <= 2^112. */
#include "wordform.h"
#include <assert.h>

typedef __int128 Wide;
typedef unsigned __int128 UWide;

void wordform_import(WfForm *out, const qfb_t f)
{
    ulong hi, lo;
    fmpz_get_uiui(&hi, &lo, f->c);
    out->a = fmpz_get_ui(f->a);
    out->b = fmpz_get_si(f->b);
    out->c = (UWide)hi << 64 | lo;
}

void wordform_export(qfb_t out, const WfForm *f)
{
    fmpz_set_ui(out->a, f->a);
    fmpz_set_si(out->b, f->b);
    fmpz_set_uiui(out->c, (ulong)(f->c >> 64), (ulong)f->c);
}

/* Return gcd(x,m) and coefficients u,v satisfying u*x+v*m=gcd.
   All Euclidean inputs and all Bezout coefficients fit signed words. */
static uint64_t bezout(int64_t x, uint64_t m, int64_t *u, int64_t *v)
{
    uint64_t r = m, s = x < 0 ? (uint64_t)-x : (uint64_t)x;
    int64_t a = 0, b = 1;
    while (s) {
        uint64_t q = r/s;
        uint64_t t = r-q*s;
        int64_t next = a-(int64_t)q*b;
        r = s;
        s = t;
        a = b;
        b = next;
    }
    *u = x < 0 ? -a : a;
    if (v) *v = (int64_t)(((Wide)r-(Wide)*u*x)/(Wide)m);
    return r;
}

static uint64_t mod_word(Wide x, uint64_t m)
{
    Wide r = x % (Wide)m;
    return (uint64_t)(r < 0 ? r + m : r);
}

/* Exact nearest quotient. A floating estimate for large operands saves a
   two-limb division. The two integer comparisons correct any rounding. */
static uint64_t near_quotient(Wide positive_b, Wide a)
{
    if (positive_b <= 3*a) return 1;
    UWide n = (UWide)(positive_b+a), d = (UWide)(2*a);
    if (n <= UINT64_MAX) return (uint64_t)n/(uint64_t)d;
    uint64_t q = (uint64_t)((double)n/(double)d);
    UWide product = q*d;
    while (product > n) {
        --q;
        product -= d;
    }
    while (n-product >= d) {
        ++q;
        product += d;
    }
    return q;
}

static void reduce(WfForm *out, Wide a, Wide b, Wide c)
{
    for (;;) {
        if (a > c) {
            Wide tmp = a;
            a = c;
            c = tmp;
            b = -b;
        }
        Wide magnitude = b < 0 ? -b : b;
        if (magnitude <= a) break;
        Wide q = near_quotient(magnitude, a);
        if (b < 0) q = -q;
        Wide shift = q*a;
        c -= q*(b-shift);
        b -= 2*shift;
    }
    if (b < 0 && (a == c || a == -b)) b = -b;
    assert(a > 0 && a <= INT64_MAX && b >= INT64_MIN && b <= INT64_MAX);
    out->a = (uint64_t)a;
    out->b = (int64_t)b;
    out->c = (UWide)c;
}

#ifdef WORDFORM_SHORT
/* Select two consecutive Euclidean lattice vectors satisfying
   r = a1*u + k*v. Computing the first column's norm and the cross
   coefficient after this unimodular change greatly shortens final reduction. */
static unsigned bit_count_128(UWide a)
{
    uint64_t high = (uint64_t)(a>>64);
    if (high) return 128-(unsigned)__builtin_clzll(high);
    return 64-(unsigned)__builtin_clzll((uint64_t)a);
}

static int short_basis(WfForm *out, uint64_t a1, uint64_t a2, int64_t b,
                       Wide c, uint64_t k)
{
    /* Balance the two terms a2*r²/a1 and c*v²/a1, using
       |r|<=R and |v|<=a1/R. */
    int exponent = (int)bit_count_128((UWide)c) + 2*(int)bit_count_128(a1)
                 - (int)bit_count_128(a2);
    unsigned shift = exponent > 0 ? (unsigned)exponent/4 : 0;
    uint64_t limit = UINT64_C(1) << shift;
    if (!k || a1<=limit) return 0;
    uint64_t prev=a1, r=k;
    int64_t prev_v=0, v=1;
    int orientation=-1;
    while (r>limit) {
        uint64_t q=prev/r, next_r=prev-q*r;
        int64_t next_v=prev_v-(int64_t)q*v;
        prev=r;
        r=next_r;
        prev_v=v;
        v=next_v;
        orientation=-orientation;
    }
    Wide a = ((Wide)a2*r*r + (Wide)b*r*v + c*v*v)/a1;
    /* orientation = (r*prev_v-prev*v)/a1. Multiply the second
       vector by orientation so the transformation has determinant +1. */
    Wide middle = (2*orientation*a*prev_v-2*(Wide)a2*r-(Wide)b*v)/v;
    middle %= 2*a;
    if (middle>a) middle-=2*a;
    else if (middle < -a) middle+=2*a;
    Wide abs_disc = 4*(Wide)a2*c-(Wide)b*b;
    Wide last = (middle*middle+abs_disc)/(4*a);
    reduce(out,a,middle,last);
    return 1;
}
#endif

/* Concordant composition after removing the common factor s. The formal
   product (a2*k+b2)*k could require 168 bits. Dividing the first factor
   first leaves a quotient and remainder that can both be multiplied by k:
   c = k*quotient + (k*remainder + c2*s)/a1. With a2 >= a1 before and
   after division by s, both products and all reduced norm updates fit
   signed 128 bits for |D| <= 2^112. */
static void finish(WfForm *out, uint64_t a1, uint64_t a2, int64_t b2,
                   Wide scaled_c, uint64_t k)
{
#ifdef WORDFORM_SHORT
    if (short_basis(out,a1,a2,b2,scaled_c,k)) return;
#endif
    Wide shift = (Wide)a2*k, x = shift+b2;
    Wide quotient = x/(Wide)a1;
    Wide remainder = x-quotient*a1;
    Wide c = quotient*k + (remainder*k+scaled_c)/(Wide)a1;
    reduce(out, (Wide)a1*a2, 2*shift+b2, c);
}

void wordform_square(WfForm *out, const WfForm *f)
{
    int64_t u;
    uint64_t s = bezout(f->b, f->a, &u, NULL);
    uint64_t a = f->a/s;
    uint64_t k = mod_word(-(Wide)u*(Wide)f->c, a);
    finish(out, a, a, f->b, (Wide)f->c*s, k);
}

void wordform_compose(WfForm *out, const WfForm *f, const WfForm *g)
{
    if (f->a > g->a) {
        const WfForm *tmp = f;
        f = g;
        g = tmp;
    }
    if (f->a == 1) {
        *out = *g;
        return;
    }
    uint64_t a1 = f->a, a2 = g->a;
    int64_t u;
    uint64_t d = bezout((int64_t)(a2%a1), a1, &u, NULL);
    Wide k = (Wide)((f->b-g->b)/2)*u;
    Wide scaled_c = (Wide)g->c;
    if (d > 1) {
        int64_t v, w;
        uint64_t s = bezout((f->b+g->b)/2, d, &v, &w);
        k = (Wide)mod_word(k,a1)*w - (Wide)v*scaled_c;
        a1 /= s;
        a2 /= s;
        scaled_c *= s;
    }
    finish(out, a1, a2, g->b, scaled_c, mod_word(k,a1));
}
