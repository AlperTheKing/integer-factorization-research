#include "subsum.h"
#include <flint/ulong_extras.h>
#include <math.h>

/* N-independent lookup, shared by all candidate inputs. One short for every
   residue, including non-residues; the plain builder covers the rare tail. */
enum { LIMIT = 1531, MAX_PRIMES = 256 };
static unsigned primes[MAX_PRIMES], offsets[MAX_PRIMES], count;
static uint16_t *roots;

size_t sss_cache_init(void)
{
    if (roots) abort();
    unsigned cells = 0;
    for (unsigned p = 3; p <= LIMIT; p = (unsigned)n_nextprime(p, 1)) {
        if (count == MAX_PRIMES) abort();
        primes[count] = p;
        offsets[count++] = cells;
        cells += p;
    }
    roots = calloc(cells, sizeof(*roots));
    if (!roots) abort();
    for (unsigned i = 0; i < count; ++i) {
        unsigned p = primes[i];
        for (unsigned j = 1; j <= p/2; ++j) roots[offsets[i] + j*j % p] = (uint16_t)j;
    }
    return cells*sizeof(*roots) + sizeof(primes) + sizeof(offsets) + sizeof(count) + sizeof(roots);
}

void sss_cache_clear(void)
{
    free(roots); roots = NULL; count = 0;
}

Word sss_cached_base(SssBase *b, Word n)
{
    if (!roots || n <= UINT64_MAX || n >> 104) abort();
    b->n = n;
    if (!(n & 1)) return 2;
    uint64_t s = (uint64_t)sqrt((double)n);
    while ((Word)s*s < n) ++s;
    while ((Word)(s-1)*(s-1) >= n) --s;
    if ((Word)s*s == n) return s;
    b->ceil_root = s;
    b->p[0] = 2;
    b->root[0] = (unsigned)((1 ^ s) & 1);
    unsigned used = 1;
    for (unsigned i = 0; i < count; ++i) {
        unsigned p = primes[i], value = (unsigned)(n % p);
        if (!value) return p;
        unsigned r = roots[offsets[i] + value];
        if (!r) continue;
        unsigned shift = (unsigned)(s % p);
        unsigned u = r >= shift ? r - shift : r + p - shift;
        unsigned v = p - r >= shift ? p - r - shift : 2*p - r - shift;
        b->p[used] = p;
        b->root[used++] = u < v ? u : v;
        if (used == SSS_FB) return 0;
    }
    return sss_base(b, n);
}

#ifdef CFRAC_ORDER_PANEL
/* Reuse the input-independent residue tables for another discriminant.
   Return a divisor of n when encountered. A prime dividing only k is a
   legitimate ramified factor-base prime with square root zero. Here root[]
   stores absolute square roots of k*n, and ceil_root is unused. */
Word sss_multiplier_base(SssBase *b, Word n, unsigned k)
{
    if (!roots || n <= UINT64_MAX || n >> 104 || !(k&1) || k>31) abort();
    if (!(n&1)) return 2;
    b->n = n;
    b->ceil_root = 0;
    b->p[0] = 2;
    b->root[0] = 1;
    unsigned used = 1, p = 2;
    for (unsigned i = 0; used < SSS_FB; ++i) {
        p = i<count ? primes[i] : (unsigned)n_nextprime(p,1);
        unsigned rem = (unsigned)(n%p);
        if (!rem) return p;
        unsigned d = k*rem % p;
        unsigned r = i<count ? roots[offsets[i]+d] : (unsigned)n_sqrtmod(d,p);
        if (d && !r) continue;
        b->p[used] = p;
        b->root[used++] = r;
    }
    return 0;
}
#endif
