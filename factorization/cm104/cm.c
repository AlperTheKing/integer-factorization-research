/* Fixed-curve ECM collision searches on the Kummer x-line. */
#include "cm_internal.h"

static const unsigned offsets[BABIES] = {1, 7, 11, 13};

static void multiples(Ring *r, Point q, Point stride, unsigned last, int minus_two, Point *out)
{
    Point giants[WIDE_LAST_K + 1];
    giants[1] = stride;
    for (unsigned k = FIRST_K; k <= last; ++k) {
        if (!stride.z || !stride.x) {
            /* Never supply a globally exceptional difference to xADD.
               Q was checked to have two unit coordinates. */
            giants[k] = ladder_curve(r, q, 30 * k, 0, minus_two);
        } else if (k & 1) {
            Point a = giants[k / 2], b = giants[k / 2 + 1];
            giants[k] = minus_two ? dadd8(r, a, b, stride, 0) : dadd(r, a, b, stride, 0);
        } else {
            Point a = giants[k / 2];
            giants[k] = minus_two ? dbl8(r, a) : dbl(r, a);
        }
        out[k - FIRST_K] = giants[k];
    }
}

static Word split(Word n, unsigned x0, int folded, int *event)
{
    if (n < 3 || !(n & 1) || n >> 104 || (x0 != 2 && x0 != 3) ||
        (folded != 0 && folded != 1)) abort();
    if (n % 5 == 0) { if (n == 5) return 0; *event = 1; return 5; }
    if (x0 == 3 && n % 3 == 0) { if (n == 3) return 0; *event = 1; return 3; }
    Ring r;
    ring_init(&r, n);
    Word x = add(&r, r.one, r.one);
    if (x0 == 3) x = add(&r, x, r.one);
    Point q = ladder(&r, (Point){x, r.one}, stage_exponent(), x0);
    Word d = exceptional_factor(&r, q);
    if (d) { *event = 1; return d; }
    if (!q.x || !q.z) return 0;

    Point stride = ladder(&r, q, 30, 0);
    d = exceptional_factor(&r, stride);
    if (d) { *event = 2; return d; }
    Point points[POINTS];
    for (unsigned j = 0; j < BABIES; ++j) points[j] = ladder(&r, q, offsets[j], 0);
    multiples(&r, q, stride, LAST_K, 0, points + BABIES);
    Word affine[POINTS], squares[POINTS];
    d = normalize(&r, points, affine, POINTS);
    if (d) { *event = 2; return d; }
    if (folded)
        for (unsigned i = 0; i < POINTS; ++i)
            if (points[i].z) squares[i] = sqr(&r, affine[i]);
    for (unsigned start = BABIES; start < POINTS; start += 8) {
        unsigned end = start + 8 < POINTS ? start + 8 : POINTS;
        d = compare_block(&r, points, affine, folded ? squares : affine, start, end, folded, event);
        if (d) return d;
    }
    return 0;
}

Word cm_split_detail(Word n, unsigned x0, int folded, int *stage)
{
    int event = 0;
    Word d = split(n, x0, folded, &event);
    if (d && (d <= 1 || d >= n || n % d)) abort();
    if (stage) *stage = event;
    return d;
}

Word cm_split(Word n, unsigned x0, int folded)
{
    return cm_split_detail(n, x0, folded, NULL);
}

/* The x-coordinate of psi(P), in homogeneous coordinates. Both O and
   the rational 2-torsion point (0,0) map to O under this degree-2 map. */
static Point psi(Ring *r, Point p)
{
    Word xz = mul(r, p.x, p.z);
    Word numerator = add(r, sqr(r, p.x), times_eight(r, add(r, xz, sqr(r, p.z))));
    return (Point){sub(r, 0, numerator), add(r, xz, xz)};
}

static Word image_block(Ring *r, const Point *points, const Word *x, unsigned babies,
                        unsigned start, unsigned end, int *event)
{
    Word product = r->one;
    for (unsigned i = start; i < end; ++i) if (points[i].z)
        for (unsigned j = 0; j < babies; ++j) if (points[j].z)
            product = mul(r, product, sub(r, x[i], x[j]));
    Word g = gcd_word(r->n, product);
    if (g == 1) return 0;
    if (babies == BABIES && g < r->n) { *event = 3; return g; }
    /* Ordinary babies first, then their images. Replay also distinguishes
       primes when different colliding pairs saturated the block product. */
    for (unsigned group = 0; group < babies; group += BABIES) {
        for (unsigned i = start; i < end; ++i) if (points[i].z) {
            for (unsigned j = group; j < group + BABIES; ++j) if (points[j].z) {
                Word d = proper_gcd(r->n, sub(r, x[i], x[j]));
                if (d) { *event = group == 0 ? 3 : 4; return d; }
            }
        }
    }
    return 0;
}

static Word split_minus2(Word n, unsigned x0, unsigned mode, int *event)
{
    if (n < 3 || !(n & 1) || n >> 104 || (x0 != 2 && x0 != 3) || mode > 2) abort();
    /* For odd n, the cubic has good reduction everywhere. The twist
       coefficient B is 56 or 123; handle its odd prime divisors. */
    if (x0 == 3 && n % 3 == 0) { if (n == 3) return 0; *event = 1; return 3; }
    unsigned bad = x0 == 2 ? 7 : 41;
    if (n % bad == 0) { if (n == bad) return 0; *event = 1; return bad; }
    Ring r;
    ring_init(&r, n);
    Word x = add(&r, r.one, r.one);
    if (x0 == 3) x = add(&r, x, r.one);
    Point q = ladder_curve(&r, (Point){x, r.one}, stage_exponent(), x0, 1);
    Word d = exceptional_factor(&r, q);
    if (d) { *event = 1; return d; }
    if (!q.x || !q.z) return 0;
    Point stride = ladder_curve(&r, q, 30, 0, 1);
    d = exceptional_factor(&r, stride);
    if (d) { *event = 2; return d; }

    unsigned last = mode == 2 ? WIDE_LAST_K : LAST_K;
    unsigned babies = mode == 1 ? 2 * BABIES : BABIES;
    unsigned count = babies + last - FIRST_K + 1;
    Point points[MAX_POINTS];
    for (unsigned j = 0; j < BABIES; ++j) {
        points[j] = ladder_curve(&r, q, offsets[j], 0, 1);
        if (mode == 1) points[BABIES + j] = psi(&r, points[j]);
    }
    multiples(&r, q, stride, last, 1, points + babies);
    Word affine[MAX_POINTS];
    d = normalize(&r, points, affine, count);
    if (d) { *event = 2; return d; }
    for (unsigned start = babies; start < count; start += 8) {
        unsigned end = start + 8 < count ? start + 8 : count;
        d = image_block(&r, points, affine, babies, start, end, event);
        if (d) return d;
    }
    return 0;
}

Word cm_minus2_split(Word n, unsigned x0, unsigned mode, int *stage)
{
    int event = 0;
    Word d = split_minus2(n, x0, mode, &event);
    if (d && (d <= 1 || d >= n || n % d)) abort();
    if (stage) *stage = event;
    return d;
}
