#include "experiment.h"
#include <limits.h>

enum { TILE = 128, LEVELS = 8, GUARD = 3 };
_Static_assert(TILE == (1 << (LEVELS - 1)) && LEVELS <= (1 << GUARD),
               "scaled remainder precision must cover all truncations");
static unsigned char smallest_odd[SMALL_BOUND / 2 + 1];
static mpz_t primorial, product[2 * TILE], remainder[LEVELS], scratch, support;

void batch_init(void)
{
#ifdef BATCH104_ECM
    buchstab_init();
#endif
    /* Every odd composite <=65521 has a least prime factor <=251. */
    for (unsigned p = 3; p * p <= SMALL_BOUND; p += 2) {
        if (smallest_odd[p / 2]) continue;
        for (unsigned j = p * p; j <= SMALL_BOUND; j += 2 * p)
            if (!smallest_odd[j / 2]) smallest_odd[j / 2] = (unsigned char)p;
    }
    mpz_init_set_ui(primorial, 1);
    unsigned long chunk = 2;
    for (unsigned p = 3; p <= SMALL_BOUND; p += 2) {
        if (smallest_odd[p / 2]) continue;
        if (chunk > ULONG_MAX / p) {
            mpz_mul_ui(primorial, primorial, chunk);
            chunk = 1;
        }
        chunk *= p;
    }
    mpz_mul_ui(primorial, primorial, chunk);
    for (unsigned i = 1; i < 2 * TILE; ++i) mpz_init(product[i]);
    for (unsigned i = 0; i < LEVELS; ++i) mpz_init(remainder[i]);
    mpz_inits(scratch, support, NULL);
}

void batch_clear(void)
{
    for (unsigned i = 1; i < 2 * TILE; ++i) mpz_clear(product[i]);
    for (unsigned i = 0; i < LEVELS; ++i) mpz_clear(remainder[i]);
    mpz_clears(primorial, scratch, support, NULL);
}

static size_t limb_bytes(mpz_srcptr z)
{
    return (size_t)z->_mp_alloc * sizeof(mp_limb_t);
}

size_t batch_owned_bytes(void)
{
    size_t b = sizeof(smallest_odd) + sizeof(primorial) + sizeof(product)
             + sizeof(remainder) + sizeof(scratch) + sizeof(support)
             + limb_bytes(primorial) + limb_bytes(scratch) + limb_bytes(support);
    for (unsigned i = 1; i < 2 * TILE; ++i) b += limb_bytes(product[i]);
    for (unsigned i = 0; i < LEVELS; ++i) b += limb_bytes(remainder[i]);
    return b;
}

#ifdef BATCH104_CHECK_TREE
/* Test-only seam at the boundary between the remainder tree and factoring. */
extern void batch_check_leaf(Word n, mpz_srcptr r);
size_t batch_check_wraps;

void batch_check_numerator(mpz_srcptr x)
{
    mpz_set(primorial, x);
}

static void finish(Word n, mpz_srcptr z, mpz_srcptr r, Factors *out, int backend)
{
    (void)z; (void)out; (void)backend;
    batch_check_leaf(n, r);
}
#else
/* One copy was already removed with the squarefree gcd. */
static Word strip_extra(Word n, unsigned p, Factors *out)
{
    unsigned e = 1;
    while (n % p == 0) {
        n /= p;
        ++e;
    }
    factor_add(out, p, e);
    return n;
}

static void finish(Word n, mpz_srcptr z, mpz_srcptr r, Factors *out, int backend)
{
    mpz_gcd(support, z, r);
    Word g = word_from_mpz(support);
    if (g > 1) {
        n /= g;
        if (g <= SMALL_BOUND) {
            unsigned t = (unsigned)g;
            while (t > 1) {
                unsigned p = (t & 1) ? smallest_odd[t / 2] : 2;
                if (!p) p = t;
                n = strip_extra(n, p, out);
                t /= p;
            }
        } else {
            Factors labels = {.count = 0};
            /* Label this known smooth, squarefree divisor with the same
               routine for both residual backends and all three heads. */
            back_factor(g, &labels, 0);
            for (unsigned j = 0; j < labels.count; ++j) {
                if (labels.prime[j] > SMALL_BOUND || labels.exp[j] != 1) abort();
                n = strip_extra(n, (unsigned)labels.prime[j], out);
            }
        }
    }
    if (n > 1) {
#ifdef BATCH104_PORTFOLIO
        if (backend >= 20) {
            extern void portfolio_rough(Word, Factors *, unsigned);
            portfolio_rough(n, out, (unsigned)backend - 20);
            return;
        }
#endif
#ifdef BATCH104_QS
        if (backend >= 10) {
            int policy = backend - 10;
#ifdef BATCH104_MIX
            /* The initial support is observed in this call, before any
               residual is split. Descendants inherit the selected policy. */
            if (backend == 19) policy = g > 1 ? 8 : 2;
#endif
            qs_policy_rough(n, out, policy);
            return;
        }
#endif
#ifdef BATCH104_ECM
        if (backend >= 2) {
            ecm_rough(n, out, backend - 2);
            return;
        }
#endif
        back_rough(n, out, backend);
    }
}
#endif

typedef struct {
    const Word *in;
    Factors *out;
    unsigned leaves, count;
    int scaled, backend;
} Tile;

static mp_bitcnt_t precision(unsigned node)
{
    return (mp_bitcnt_t)mpz_sizeinbase(product[node], 2) + GUARD;
}

static void descend(const Tile *tile, unsigned node, unsigned depth)
{
    mpz_srcptr value = remainder[depth];
    if (node >= tile->leaves) {
        unsigned i = node - tile->leaves;
        if (i >= tile->count) return;
        if (tile->scaled) {
            /* The upward correction in leaf residue units is strictly <1.
               Rounding up recovers r or, across the wrap at zero, n. */
            mpz_mul(scratch, value, product[node]);
            mpz_cdiv_q_2exp(scratch, scratch, precision(node));
            if (mpz_cmp(scratch, product[node]) == 0) {
#ifdef BATCH104_CHECK_TREE
                ++batch_check_wraps;
#endif
                mpz_set_ui(scratch, 0);
            }
            value = scratch;
        }
        finish(tile->in[i], product[node], value, tile->out + i, tile->backend);
        return;
    }
    mpz_ptr next = remainder[depth + 1];
    for (unsigned child = 2 * node; child <= 2 * node + 1; ++child) {
        if (tile->scaled) {
            /* The fraction for child m is the parent's fraction multiplied
               by the sibling modulus M/m, modulo one. Downward truncation
               adds <2^-GUARD to the error measured in residue units. */
            mp_bitcnt_t bits = precision(node);
            mpz_mul(scratch, value, product[child ^ 1]);
            mpz_tdiv_r_2exp(scratch, scratch, bits);
            mpz_tdiv_q_2exp(next, scratch, bits - precision(child));
        } else {
            mpz_mod(next, value, product[child]);
        }
        descend(tile, child, depth + 1);
    }
}

void batch_factor(const Word *in, Factors *out, size_t count, int mode, int backend)
{
    if (mode < 0 || mode > 2) abort();
    if (mode == 0) {
        for (size_t i = 0; i < count; ++i) {
            if (!in[i]) abort();
            word_to_mpz(product[1], in[i]);
            mpz_mod(remainder[0], primorial, product[1]);
            finish(in[i], product[1], remainder[0], out + i, backend);
        }
        return;
    }
    while (count) {
        unsigned used = count < TILE ? (unsigned)count : TILE;
        unsigned leaves = 1;
        while (leaves < used) leaves *= 2;
        for (unsigned i = 0; i < leaves; ++i) {
            if (i < used && !in[i]) abort();
            word_to_mpz(product[leaves + i], i < used ? in[i] : 1);
        }
        for (unsigned i = leaves - 1; i; --i)
            mpz_mul(product[i], product[2 * i], product[2 * i + 1]);
        mpz_mod(remainder[0], primorial, product[1]);
        if (mode == 2) {
            mpz_mul_2exp(scratch, remainder[0], precision(1));
            mpz_fdiv_q(remainder[0], scratch, product[1]);
        }
        Tile tile = {in, out, leaves, used, mode == 2, backend};
        descend(&tile, 1, 0);
        in += used;
        out += used;
        count -= used;
    }
}
