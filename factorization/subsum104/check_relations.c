/* Native collector check. Link this file with relations.c, pinned scalar
   YAFU limb2.o and GMP; no relation generator or factorization oracle needed. */
#include "subsum.h"
#include <stdio.h>
#include <string.h>

static void require(int ok)
{
    if (!ok) abort();
}

static void reset(SssRelations *r, SssBase *b, SssStats *stats, Word n)
{
    b->n = n;
    memset(stats, 0, sizeof(*stats));
    sss_relations_reset(r, b, stats);
}

static unsigned position(const SssBase *b, unsigned p)
{
    for (unsigned i = 0; i < SSS_FB; ++i)
        if (b->p[i] == p) return i;
    abort();
}

static void move_prime(SssBase *b, unsigned p, unsigned to)
{
    unsigned from = position(b, p);
    b->p[from] = b->p[to];
    b->p[to] = p;
}

/* Check the fixture's signed integer congruence with ordinary arithmetic.
   Small inputs fit products in Word; the wide fixtures have known CRT roots. */
static Word small(SssRelations *r, const SssBase *b, Word x, int neg,
                  const uint8_t exp[SSS_FB], unsigned large)
{
    Word v = large % b->n;
    for (unsigned i = 0; i < SSS_FB; ++i)
        for (unsigned j = 0; j < exp[i]; ++j)
            v = v * b->p[i] % b->n;
    if (neg && v) v = b->n - v;
    require(x*x % b->n == v);
    Word d = sss_relation(r, x, neg, exp, large);
    require(!d || (1 < d && d < b->n && b->n % d == 0));
    return d;
}

int main(void)
{
    SssBase b = {0};
    for (unsigned p = 2, i = 0; i < SSS_FB; ++p) {
        int prime = 1;
        for (unsigned j = 2; j*j <= p; ++j)
            if (p % j == 0) { prime = 0; break; }
        if (prime) b.p[i++] = p;
    }
    /* Exercise both limbs of the parity vector, including its top prime. */
    move_prime(&b, 3, 0); move_prime(&b, 5, 64); move_prime(&b, 31, 72);
    SssRelations *r = sss_relations_new();
    require(r != NULL && sss_relations_bytes() > 0);
    SssStats stats;
    uint8_t ex[SSS_FB] = {0};

    /* 13²≡3*5, 1²≡5*31, 4²≡3*31 mod 77. The three-way
       dependency must bring 3*5*31 into the root, each exactly once. */
    reset(r, &b, &stats, 77);
    ex[0] = ex[64] = 1;
    require(!small(r, &b, 13, 0, ex, 1));
    ex[0] = 0; ex[72] = 1;
    require(!small(r, &b, 1, 0, ex, 1));
    ex[64] = 0; ex[0] = 1;
    require(small(r, &b, 4, 0, ex, 1) == 7 && stats.dependencies == 1);

    /* Each row already contains an even power of 3, plus the parity bit. */
    reset(r, &b, &stats, 143);
    memset(ex, 0, sizeof(ex)); ex[0] = 3;
    require(!small(r, &b, 40, 0, ex, 1));
    require(!small(r, &b, 183, 0, ex, 1) && stats.duplicates == 1);
    require(small(r, &b, 51, 0, ex, 1) == 11 && stats.dependencies == 1);
    reset(r, &b, &stats, 143);
    ex[0] = 201;
    unsigned rhs = 1;
    for (unsigned j = 0; j < 201; ++j) rhs = rhs * 3 % 143;
    Word found = 0;
    for (unsigned x = 1; x < 143 && !found; ++x)
        if (x*x % 143 == rhs) found = small(r, &b, x, 0, ex, 1);
    require(found != 0);

    /* For -13 modulo 77, the first matched partial pair is trivial.
       Keeping the anchor makes the next source useful. */
    reset(r, &b, &stats, 77);
    memset(ex, 0, sizeof(ex));
    require(!small(r, &b, 8, 1, ex, 13));
    require(!small(r, &b, 8, 1, ex, 13) && stats.duplicates == 1);
    require(!small(r, &b, 69, 1, ex, 13) && stats.pairs == 1);
    require(small(r, &b, 36, 1, ex, 13) != 0 && stats.pairs == 2 && stats.dependencies == 2);
    reset(r, &b, &stats, 65);
    require(!small(r, &b, 8, 1, ex, 1) && stats.dependencies == 0);
    require(small(r, &b, 18, 1, ex, 1) == 13 && stats.dependencies == 1);
    reset(r, &b, &stats, 143);
    require(!small(r, &b, 2, 0, ex, 4));
    require(small(r, &b, 24, 0, ex, 4) == 11 && stats.pairs == 1);

    /* A globally identical root only factors via its sum in this example. */
    reset(r, &b, &stats, 77);
    require(!small(r, &b, 1, 0, ex, 1) && stats.dependencies == 1);
    ex[position(&b, 7)] = 2;
    require(small(r, &b, 7, 0, ex, 1) == 7);

    /* Construct a 78-bit CRT root of 1 without squaring a 78-bit Word. */
    Word p = ((Word)1 << 61) - 1, q = 65537, n = p*q;
    reset(r, &b, &stats, n);
    memset(ex, 0, sizeof(ex));
    Word x = 1;
    while (x % q != q - 1) x += p;
    require(x < n && x > UINT64_MAX && x % p == 1);
    require(sss_relation(r, x, 0, ex, 1) == p);

    /* Two distinct sources with identical low 64 bits, both valid roots. */
    Word power3 = 1;
    for (unsigned i = 0; i < 45; ++i) power3 *= 3;
    reset(r, &b, &stats, power3);
    ex[0] = 90;  /* 0² = (3^45)² mod 3^45 */
    require(!sss_relation(r, 0, 0, ex, 1));
    ex[0] = 0;
    ex[position(&b, 2)] = 132;
    require(!sss_relation(r, (Word)1 << 66, 0, ex, 1));
    require(stats.dependencies == 2 && stats.duplicates == 0);
    memset(ex, 0, sizeof(ex));

    /* Distinct exact squares with distinct composite partial labels. Saturate
       both tables; drops are counted and existing keys still deduplicate. */
    reset(r, &b, &stats, n);
    for (unsigned i = 2; i < 7000; ++i)
        require(!sss_relation(r, i, 0, ex, i*i));
    require(stats.capacity_drops > 0 && stats.pairs == 0);
    require(!sss_relation(r, 2, 0, ex, 4) && stats.duplicates == 1);
    reset(r, &b, &stats, n);
    require(!sss_relation(r, 2, 0, ex, 4) && stats.duplicates == 0);
    sss_relations_free(r);
    puts("passed full, signed, partial, repeated exponent, 74-column, CRT and capacity checks");
    return 0;
}
