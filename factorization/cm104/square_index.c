/* Matched degree-two Brent-Suyama continuation for the j=1728 Kummer curves.
   B*y²=x³+x becomes Y²=X³+B²*X by (X,Y)=(B*x,B²*y). */
#include "cm_internal.h"

typedef struct { Word x, y, z; } Jacobian;
typedef struct {
    Ring r;
    Word a, factor, product, pending[64];
    unsigned used;
} Curve;

/* The usual Jacobian formulas distinguish equal abscissas during addition.
   A branch that differs across prime divisors gives a split. Check the
   nonzero slope denominators in batches, with individual gcds on saturation. */
static void check_denominators(Curve *c)
{
    if (c->used && !c->factor) {
        Word d = gcd_word(c->r.n, c->product);
        if (d < c->r.n) {
            if (d > 1) c->factor = d;
        } else {
            for (unsigned i = 0; i < c->used && !c->factor; ++i)
                c->factor = proper_gcd(c->r.n, c->pending[i]);
        }
    }
    c->used = 0;
    c->product = c->r.one;
}

static void note_denominator(Curve *c, Word v)
{
    if (!v || c->factor) return;
    c->pending[c->used++] = v;
    c->product = mul(&c->r, c->product, v);
    if (c->used == sizeof(c->pending) / sizeof(c->pending[0])) check_denominators(c);
}

static Jacobian twice(Curve *c, Jacobian p)
{
    Ring *r = &c->r;
    if (!p.z || !p.y) return (Jacobian){r->one, r->one, 0};
    note_denominator(c, p.y);
    Word xx = sqr(r, p.x), yy = sqr(r, p.y), yyyy = sqr(r, yy);
    Word zz = sqr(r, p.z), m = add(r, add(r, xx, xx), xx);
    m = add(r, m, mul(r, c->a, sqr(r, zz)));
    Word s = mul(r, p.x, yy);
    s = add(r, s, s);
    s = add(r, s, s);
    Word x = sub(r, sqr(r, m), add(r, s, s));
    Word y = sub(r, mul(r, m, sub(r, s, x)), times_eight(r, yyyy));
    Word yz = mul(r, p.y, p.z);
    return (Jacobian){x, y, add(r, yz, yz)};
}

static Jacobian plus(Curve *c, Jacobian p, Jacobian q)
{
    Ring *r = &c->r;
    if (!p.z) return q;
    if (!q.z) return p;
    Word zz = sqr(r, p.z), u = p.x, s = p.y, z = p.z;
    if (q.z != r->one) {
        Word qq = sqr(r, q.z);
        u = mul(r, u, qq);
        s = mul(r, s, mul(r, qq, q.z));
        z = mul(r, z, q.z);
    }
    Word h = sub(r, mul(r, q.x, zz), u);
    Word dy = sub(r, mul(r, q.y, mul(r, zz, p.z)), s);
    if (!h) {
        if (!dy) return twice(c, p);
        if (!c->factor) c->factor = proper_gcd(r->n, dy);
        return (Jacobian){r->one, r->one, 0};
    }
    note_denominator(c, h);
    Word hh = sqr(r, h), hhh = mul(r, h, hh), v = mul(r, u, hh);
    Word x = sub(r, sub(r, sqr(r, dy), hhh), add(r, v, v));
    Word y = sub(r, mul(r, dy, sub(r, v, x)), mul(r, s, hhh));
    return (Jacobian){x, y, mul(r, z, h)};
}

static Jacobian multiple(Curve *c, Jacobian base, Word k)
{
    Jacobian acc = {c->r.one, c->r.one, 0};
    while (k) {
        if (k & 1) acc = plus(c, acc, base);
        k >>= 1;
        if (k) base = twice(c, base);
    }
    return acc;
}

static Word run_square_index(Word n, unsigned x0, int *event)
{
    if (n < 3 || !(n & 1) || n >> 104 || (x0 != 2 && x0 != 3)) abort();
    *event = 1;
    if (n % 5 == 0) return n == 5 ? 0 : 5;
    if (x0 == 3 && n % 3 == 0) return n == 3 ? 0 : 3;
    Curve c = {0};
    Ring *r = &c.r;
    ring_init(r, n);
    c.product = r->one;
    Word x = add(r, r->one, r->one);
    if (x0 == 3) x = add(r, x, r->one);
    Word b = add(r, mul(r, sqr(r, x), x), x);
    c.a = sqr(r, b);
    Point base = {x, r->one}, adjacent;
    Point q = ladder_pair(r, base, stage_exponent(), x0, 0, &adjacent);
    Word d = exceptional_factor(r, q);
    if (d || !q.x || !q.z) return d;
    Point pair[] = {q, adjacent};
    Word affine_pair[2];
    d = normalize(r, pair, affine_pair, 2);
    if (d) return d;
    Jacobian full;
    if (adjacent.z) {
        /* B(1-y_Q)²=(x_(Q+P)+x_Q+x_P)(x_Q-x_P)². The known ordinate
           y_P=1 fixes the sign and requires no extraction of a square root. */
        Word u = affine_pair[0], up = affine_pair[1];
        Word curve_y2 = add(r, mul(r, sqr(r, u), u), u);
        Word chord = mul(r, add(r, add(r, up, u), x), sqr(r, sub(r, u, x)));
        Word y2 = mul(r, b, sub(r, add(r, b, curve_y2), chord));
        full = (Jacobian){mul(r, b, u), (y2 + ((y2 & 1) ? n : 0)) >> 1, r->one};
    } else {
        /* Global infinity for Q+P prevents the ordinate recovery. */
        full = multiple(&c, (Jacobian){mul(r, b, x), c.a, r->one}, stage_exponent());
        check_denominators(&c);
        if (c.factor) return c.factor;
    }
    *event = 2;
    static const unsigned indices[BABIES] = {1, 49, 121, 169};
    Point points[POINTS];
    for (unsigned j = 0; j < BABIES; ++j) {
        points[j] = ladder(r, q, indices[j], 0);
        points[j].x = mul(r, b, points[j].x);
    }
    /* T=[900]Q. Consecutive [k²]T have increment [2k+1]T and constant
       second difference [2]T, so every giant costs at most two additions. */
    Jacobian t = multiple(&c, full, 900);
    Jacobian increment = twice(&c, t);
    Jacobian giant = twice(&c, increment);
    Jacobian step = plus(&c, giant, t);
    for (unsigned k = FIRST_K; k <= LAST_K; ++k) {
        points[BABIES + k - FIRST_K] = (Point){giant.x, sqr(r, giant.z)};
        if (k < LAST_K) {
            giant = plus(&c, giant, step);
            if (k + 1 < LAST_K) step = plus(&c, step, increment);
        }
    }
    check_denominators(&c);
    if (c.factor) return c.factor;
    Word affine[POINTS];
    d = normalize(r, points, affine, POINTS);
    if (d) return d;
    for (unsigned start = BABIES; start < POINTS; start += 8) {
        unsigned end = start + 8 < POINTS ? start + 8 : POINTS;
        d = compare_block(r, points, affine, affine, start, end, 0, event);
        if (d) return d;
    }
    return 0;
}

Word cm_square_index(Word n, unsigned x0, int *stage)
{
    int event;
    Word d = run_square_index(n, x0, &event);
    if (d && (d <= 1 || d >= n || n % d)) abort();
    if (stage) *stage = d ? event : 0;
    return d;
}
