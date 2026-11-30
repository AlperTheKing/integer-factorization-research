/* Supplement to the frozen hybrid driver, included after its common entry ABI. */
#include <flint/mpn_extras.h>
#include <flint/ulong_extras.h>

enum search_method { NO_SEARCH, R1, R2, RIMAGE, PRODUCT_TREE, FLINT_SCAN };
enum { PRIME_BOUND = (1 << 20) - 1, BLOCK_PRIMES = 64 };
typedef int (*search_fn)(mpz_ptr, mpz_srcptr, unsigned);

struct search_context {
    enum search_method method;
    search_fn hidden;
    const ulong *primes;
    size_t count, leaves;
    mpz_t *tree;
};

static void search_setup(struct search_context *s)
{
    if (s->method == R1 || s->method == R2 || s->method == RIMAGE) {
        const char *lib = getenv("RESIDUE_LIB");
        if (!lib || !*lib) fail("RESIDUE_LIB required for the chosen search");
        s->hidden = (search_fn)entry_point(lib, "pp_hidden");
        int (*init)(unsigned) = (int (*)(unsigned))entry_point(lib, "pp_hidden_init_mode");
        unsigned mode = s->method == R1 ? 0 : s->method == R2 ? 1 : 2;
        if (init(mode) != 1) fail("power-residue initialization failed");
        return;
    }
    if (s->method != PRODUCT_TREE && s->method != FLINT_SCAN) return;
    s->count = n_prime_pi(PRIME_BOUND);
    s->primes = n_primes_arr_readonly(s->count);
    if (s->method == FLINT_SCAN) return;
    size_t blocks = (s->count + BLOCK_PRIMES - 1)/BLOCK_PRIMES;
    s->leaves = 1;
    while (s->leaves < blocks) s->leaves *= 2;
    s->tree = calloc(2*s->leaves, sizeof(*s->tree));
    if (!s->tree) fail("out of memory in prime product tree");
    for (size_t i = 1; i < 2*s->leaves; ++i) mpz_init_set_ui(s->tree[i], 1);
    for (size_t j = 0; j < s->count; ++j) {
        size_t i = s->leaves + j/BLOCK_PRIMES;
        mpz_mul_ui(s->tree[i], s->tree[i], s->primes[j]);
    }
    for (size_t i = s->leaves-1; i; --i)
        mpz_mul(s->tree[i], s->tree[2*i], s->tree[2*i+1]);
}

static void search_clear(struct search_context *s)
{
    if (!s->tree) return;
    for (size_t i = 1; i < 2*s->leaves; ++i) mpz_clear(s->tree[i]);
    free(s->tree);
}

static int primorial_divisor(mpz_ptr out, mpz_srcptr n, const struct search_context *s)
{
    mpz_t g, left;
    mpz_inits(g, left, NULL);
    int hit = 0;
    /* Disjoint consecutive blocks of 64, 64, 128, 256, ... primes. */
    for (size_t first = 0; first < s->leaves; ) {
        size_t width = first ? first : 1;
        size_t index = (s->leaves + first)/width;
        first += width;
        mpz_gcd(g, n, s->tree[index]);
        if (mpz_cmp_ui(g, 1) == 0) continue;
        while (index < s->leaves) {
            index *= 2;
            mpz_gcd(left, g, s->tree[index]);
            if (mpz_cmp_ui(left, 1) == 0) ++index;
            else mpz_swap(left, g);
        }
        size_t j = (index-s->leaves)*BLOCK_PRIMES;
        size_t stop = j + BLOCK_PRIMES < s->count ? j + BLOCK_PRIMES : s->count;
        for (; j < stop; ++j) {
            if (mpz_divisible_ui_p(g, s->primes[j])) {
                mpz_set_ui(out, s->primes[j]);
                hit = 1;
                break;
            }
        }
        if (!hit) fail("inconsistent product-tree witness");
        break;
    }
    mpz_clears(g, left, NULL);
    return hit;
}

static int find_divisor(mpz_ptr out, mpz_srcptr n, const struct search_context *s)
{
    if (s->method == PRODUCT_TREE) return primorial_divisor(out, n, s);
    if (s->method == FLINT_SCAN) {
        if (mpz_even_p(n)) {
            mpz_set_ui(out, 2);
            return 1;
        }
        int i = flint_mpn_factor_trial(mpz_limbs_read(n), (mp_size_t)mpz_size(n), 1, s->count);
        if (!i) return 0;
        mpz_set_ui(out, s->primes[i]);
        return 1;
    }
    unsigned mode = s->method == R1 ? 0 : s->method == R2 ? 1 : 2;
    return s->hidden(out, n, mode);
}

static slong full_flint_entries(struct entry **out, const fmpz_t base, unsigned long scale)
{
    fmpz_factor_t fac;
    fmpz_factor_init(fac);
    fmpz_factor(fac, base);
    slong len = fac->num;
    if (fac->sign != 1 || len < 0) fail("incomplete FLINT output");
    struct entry *items = len ? calloc((size_t)len, sizeof(*items)) : NULL;
    if (len && !items) fail("out of memory");
    for (slong i = 0; i < len; ++i) {
        mpz_init(items[i].p);
        fmpz_get_mpz(items[i].p, fac->p+i);
        if (mpz_cmp_ui(items[i].p, 2)<0 || !fac->exp[i] || fac->exp[i] > ULONG_MAX/scale)
            fail("invalid prime power returned by FLINT");
        items[i].e = scale * fac->exp[i];
    }
    fmpz_factor_clear(fac);
    *out = items;
    return len;
}

static slong factor_piece(struct entry **out, mpz_srcptr n, rust_stage_fn rust)
{
    mpz_t base;
    mpz_init(base);
    int degree = rust(base, n, 1);
    if (degree < 1 || mpz_sgn(base) < 1) fail("invalid piece power stage");
    slong len;
    if (degree == 1) {
        len = pp_pari_factor(out, n);
    } else {
        fmpz_t f;
        fmpz_init(f);
        fmpz_set_mpz(f, base);
        len = full_flint_entries(out, f, (unsigned)degree);
        fmpz_clear(f);
    }
    mpz_clear(base);
    if (len < 1) fail("invalid nontrivial piece factorization");
    return len;
}

static slong factor_split(struct entry **out, mpz_srcptr n, mpz_srcptr divisor,
                          rust_stage_fn rust, unsigned *jobs)
{
    mpz_t residual;
    mpz_init(residual);
    mp_bitcnt_t copies = mpz_remove(residual, n, divisor);
    if (!copies) fail("reported divisor does not divide input");
    struct entry *first = NULL;
    slong len = factor_piece(&first, divisor, rust);
    *jobs = 1;
    for (slong i=0; i<len; ++i) {
        if (first[i].e > ULONG_MAX/copies) fail("piece multiplicity overflow");
        first[i].e *= copies;
    }
    if (mpz_cmp_ui(residual, 1) > 0) {
        struct entry *second = NULL;
        slong count = factor_piece(&second, residual, rust);
        if (len > LONG_MAX-count || (size_t)(len+count) > SIZE_MAX/sizeof(*first))
            fail("factor list too large");
        struct entry *merged = realloc(first, (size_t)(len+count)*sizeof(*first));
        if (!merged) fail("out of memory combining factor vectors");
        first = merged;
        memcpy(first+len, second, (size_t)count*sizeof(*first));
        free(second);  /* The combined vector owns the transferred GMP objects. */
        len += count;
        ++*jobs;
    }
    mpz_clear(residual);
    *out = first;
    return len;
}
