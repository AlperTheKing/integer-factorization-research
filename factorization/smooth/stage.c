/* Independent bounded-valuation benchmark. Reuse the archived pilot's exact
   fixture generator and three GMP baseline kernels so comparisons stay paired.
   Compile this file with tree.c, limb.c, support.c, and multimod.c. */
#define SMOOTH_STAGE
#include "pilot.c"
#include "tree.h"

void limb_init(void);
void limb_clear(void);
void limb_factor(uint16_t [], mpz_t, const mpz_t);
void support_init(void);
void support_clear(void);
void support_factor(uint16_t [], mpz_t, const mpz_t, int);
void multimod_init(void);
void multimod_clear(void);
void multimod_factor(uint16_t [], mpz_t, const mpz_t, int);

enum Kernel { K_WORD, K_BLOCK, K_CUBE, K_RANGE, K_TRIAL, K_TREE, K_LIMB,
              K_SUPPORT, K_CARRY, K_MULTI, K_MULTI_CUBE, K_COUNT };
static const char *const kernel_name[] = {
    "GMP-trial", "GMP-word-block", "GMP-valuation-block",
    "FLINT-trial-range", "FLINT-trial", "GMP-support-tree", "limb-squares",
    "support-remainder", "support-carry", "FLINT-multimod", "FLINT-multimod-cube"
};
enum Population { BROAD, SPARSE, FULL_WIDTH };
static const char *const population_name[] = {
    "168-prime-alphabet", "8-prime-alphabet", "uniform-full-width"
};

typedef struct {
    Input input;
    mpz_t expected_cofactor;
} Sample;

typedef struct {
    Factors f;
    mpz_t residual;
} Answer;

typedef struct {
    fmpz_factor_t fac;
    fmpz_t product;
    mpz_t scratch, primorial;
} StageWork;

/* Store the unbounded, unconditioned lower bits. All panel widths are
   multiples of 64. SplitMix64 word order is identical on every platform. */
static void uniform_input(Input *x, unsigned bits, uint64_t *state)
{
    uint64_t words[32];
    size_t len = bits / 64;
    if (!len || len > 32 || bits % 64)
        fail("unsupported test width");
    for (size_t i = 0; i < len; ++i)
        words[i] = random64(state);
    words[0] |= UINT64_C(1) << 63;
    mpz_import(x->n, len, 1, sizeof(*words), 0, 0, words);
    fmpz_set_mpz(x->fn, x->n);
}

/* The reference divides once per copy, independently of the timed extraction
   methods. Also require reconstruction, coprimality, and (where available)
   all the construction-time valuations. */
static void prepare_reference(Sample *s, int smooth, StageWork *w)
{
    Factors expected = {{0}};
    mpz_set(s->expected_cofactor, s->input.n);
    for (int i = 0; i < PRIME_COUNT; ++i) {
        while (mpz_divisible_ui_p(s->expected_cofactor, primes[i])) {
            if (expected.exp[i] == UINT16_MAX)
                fail("reference exponent overflow");
            ++expected.exp[i];
            mpz_divexact_ui(s->expected_cofactor, s->expected_cofactor, primes[i]);
        }
    }
    if (smooth && (memcmp(&expected, &s->input.expected, sizeof(expected))
                   || mpz_cmp_ui(s->expected_cofactor, 1)))
        fail("smooth constructor and independent oracle disagree");
    s->input.expected = expected;
    mpz_gcd(w->scratch, s->expected_cofactor, w->primorial);
    if (mpz_cmp_ui(w->scratch, 1))
        fail("cofactor is not coprime to the primorial");
    mpz_t power;
    mpz_init(power);
    mpz_set(w->scratch, s->expected_cofactor);
    for (int i = 0; i < PRIME_COUNT; ++i) {
        if (!expected.exp[i]) continue;
        mpz_ui_pow_ui(power, primes[i], expected.exp[i]);
        mpz_mul(w->scratch, w->scratch, power);
    }
    mpz_clear(power);
    if (mpz_cmp(w->scratch, s->input.n))
        fail("oracle reconstruction failed");
}

/* Native FLINT inputs are prebuilt. In the pinned implementation, trial
   appends its missed cofactor, whereas trial_range omits it. On small native
   integers both APIs may fully factor beyond the requested bound. */
static void native_flint(enum Kernel k, StageWork *w, const Input *x, Answer *a)
{
    int complete = k == K_TRIAL
        ? fmpz_factor_trial(w->fac, x->fn, PRIME_COUNT)
        : fmpz_factor_trial_range(w->fac, x->fn, 0, PRIME_COUNT);
    memset(&a->f, 0, sizeof(a->f));
    if (w->fac->sign != 1)
        fail("invalid FLINT sign");
    slong used = w->fac->num;
    if (complete) {
        mpz_set_ui(a->residual, 1);
    } else if (k == K_TRIAL) {
        if (used < 1 || w->fac->exp[used - 1] != 1)
            fail("missing FLINT trial cofactor");
        fmpz_get_mpz(a->residual, w->fac->p + --used);
    } else if (!used) {
        mpz_set(a->residual, x->n);
    } else {
        fmpz_factor_expand(w->product, w->fac);
        if (fmpz_abs_fits_ui(w->product)) {
            mpz_divexact_ui(a->residual, x->n, fmpz_get_ui(w->product));
        } else {
            fmpz_get_mpz(w->scratch, w->product);
            mpz_divexact(a->residual, x->n, w->scratch);
        }
    }
    for (slong j = 0; j < used; ++j) {
        const fmpz *p = w->fac->p + j;
        ulong e = w->fac->exp[j];
        if (fmpz_cmp_ui(p, BOUND) > 0) {
            if (!complete)
                fail("unexpected extra FLINT factor");
            fmpz_get_mpz(w->scratch, p);
            mpz_pow_ui(w->scratch, w->scratch, e);
            mpz_mul(a->residual, a->residual, w->scratch);
        } else {
            int i = prime_index[fmpz_get_ui(p)];
            if (i < 0 || !e || e > UINT16_MAX || a->f.exp[i])
                fail("invalid FLINT prime or exponent");
            a->f.exp[i] = (uint16_t)e;
        }
    }
}

static void apply_kernel(enum Kernel k, StageWork *w, const Input *x, Answer *a)
{
    switch (k) {
    case K_WORD:
    case K_BLOCK:
    case K_CUBE:
        memset(&a->f, 0, sizeof(a->f));
        factor_gmp(k == K_WORD ? STRAIGHT : k == K_BLOCK ? BLOCK : VALUATION_BLOCK,
                   a->residual, x, &a->f);
        return;
    case K_RANGE:
    case K_TRIAL: native_flint(k, w, x, a); return;
    case K_TREE: tree_factor(a->f.exp, a->residual, x->n); return;
    case K_LIMB: limb_factor(a->f.exp, a->residual, x->n); return;
    case K_SUPPORT:
    case K_CARRY: support_factor(a->f.exp, a->residual, x->n, k == K_CARRY); return;
    case K_MULTI:
    case K_MULTI_CUBE: multimod_factor(a->f.exp, a->residual, x->n, k == K_MULTI_CUBE); return;
    default: fail("unknown kernel");
    }
}

static void verify_answer(enum Kernel k, const Sample *s, const Answer *a, size_t row)
{
    if (mpz_cmp(s->expected_cofactor, a->residual) ||
        memcmp(&s->input.expected, &a->f, sizeof(a->f))) {
        gmp_fprintf(stderr, "%s failed row %zu n=%Zd expected_cofactor=%Zd returned=%Zd\n",
                    kernel_name[k], row, s->input.n, s->expected_cofactor, a->residual);
        for (int i = 0; i < PRIME_COUNT; ++i)
            if (s->input.expected.exp[i] != a->f.exp[i])
                fprintf(stderr, "prime %lu expected %u returned %u\n", primes[i],
                        s->input.expected.exp[i], a->f.exp[i]);
        exit(EXIT_FAILURE);
    }
}

static void selftest(StageWork *w, Sample *s, Answer *a)
{
    /* Covers unbounded factor(s) returned by native FLINT's one-word branch,
       remainders in the two multiword APIs, and a large all-smooth power. */
    for (int j = 0; j < 9; ++j) {
        switch (j) {
        case 0: mpz_set_ui(s->input.n, 1); break;
        case 1: mpz_set_ui(s->input.n, 2); break;
        case 2: mpz_set_ui(s->input.n, 997); break;
        case 3: mpz_set_ui(s->input.n, 1009); break;
        case 4: mpz_ui_pow_ui(s->input.n, 1009, 3);
                mpz_mul_ui(s->input.n, s->input.n, 1013UL * 9); break;
        case 5: mpz_ui_pow_ui(s->input.n, 1009, 41); break;
        case 6: mpz_mul_ui(s->input.n, s->input.n, 997UL * 997);
                mpz_mul_2exp(s->input.n, s->input.n, 19); break;
        case 7: mpz_ui_pow_ui(s->input.n, 997, 423); break;
        default: mpz_set(s->input.n, w->primorial); break;
        }
        fmpz_set_mpz(s->input.fn, s->input.n);
        prepare_reference(s, 0, w);
        for (int k = 0; k < K_COUNT; ++k) {
            memset(&a->f, 0xff, sizeof(a->f));
            mpz_set_si(a->residual, -17);
            apply_kernel((enum Kernel)k, w, &s->input, a);
            verify_answer((enum Kernel)k, s, a, (size_t)j);
        }
    }
}

static int cmp_times(const void *aa, const void *bb)
{
    uint64_t a = *(const uint64_t *)aa, b = *(const uint64_t *)bb;
    return (a > b) - (a < b);
}

static double median_ns(const uint64_t times[K_COUNT], size_t n)
{
    uint64_t sorted[K_COUNT];
    memcpy(sorted, times, sizeof(sorted));
    qsort(sorted, K_COUNT, sizeof(*sorted), cmp_times);
    return (0.5 * (double)sorted[(K_COUNT - 1) / 2] +
            0.5 * (double)sorted[K_COUNT / 2]) / (double)n;
}

static void emit_raw(const uint64_t times[K_COUNT])
{
    for (int i = 0; i < K_COUNT; ++i)
        printf("%s%" PRIu64, i ? "," : "", times[i]);
}

static void benchmark(StageWork *w, Sample *s, Answer *out, size_t n,
                      uint64_t seed, unsigned bits, enum Population pop)
{
    uint64_t state = seed ^ ((uint64_t)bits << 32) ^ (uint64_t)pop;
    uint64_t digest = UINT64_C(14695981039346656037);
    for (size_t i = 0; i < n; ++i) {
        if (pop == FULL_WIDTH)
            uniform_input(&s[i].input, bits, &state);
        else
            make_input(&s[i].input, bits, pop == SPARSE, &state);
        prepare_reference(&s[i], pop != FULL_WIDTH, w);
        uint8_t bytes[256];
        size_t len;
        if (mpz_sizeinbase(s[i].input.n, 2) != bits)
            fail("wrong fixture bit width");
        mpz_export(bytes, &len, 1, 1, 1, 0, s[i].input.n);
        for (size_t j = 0; j < len; ++j)
            digest = (digest ^ bytes[j]) * UINT64_C(1099511628211);
    }
    uint64_t wall[K_COUNT][K_COUNT], cpu[K_COUNT][K_COUNT];
    for (int pass = -1; pass < K_COUNT; ++pass) {
        for (int slot = 0; slot < K_COUNT; ++slot) {
            enum Kernel k = (enum Kernel)((slot + (pass < 0 ? 0 : pass)) % K_COUNT);
            uint64_t wall0 = now(CLOCK_MONOTONIC);
            uint64_t cpu0 = now(CLOCK_THREAD_CPUTIME_ID);
            for (size_t i = 0; i < n; ++i)
                apply_kernel(k, w, &s[i].input, &out[i]);
            uint64_t cpu1 = now(CLOCK_THREAD_CPUTIME_ID);
            uint64_t wall1 = now(CLOCK_MONOTONIC);
            if (pass >= 0) {
                wall[k][pass] = wall1 - wall0;
                cpu[k][pass] = cpu1 - cpu0;
            }
            for (size_t i = 0; i < n; ++i)
                verify_answer(k, &s[i], &out[i], i);
        }
    }
    for (int k = 0; k < K_COUNT; ++k) {
        printf("result\t%" PRIu64 "\t%u\t%s\t%s\t%zu\t%.2f\t%.2f\t%016" PRIx64 "\t",
               seed, bits, population_name[pop], kernel_name[k], n,
               median_ns(wall[k], n), median_ns(cpu[k], n), digest);
        emit_raw(wall[k]); putchar('\t'); emit_raw(cpu[k]); putchar('\n');
    }
}

static uint64_t number(const char *text)
{
    char *end;
    if (*text < '0' || *text > '9')
        fail("invalid unsigned integer");
    errno = 0;
    uintmax_t value = strtoumax(text, &end, 10);
    if (errno || *end || value > UINT64_MAX)
        fail("invalid unsigned integer");
    return (uint64_t)value;
}

static void timed_init(const char *label, void (*init)(void))
{
    uint64_t start = now(CLOCK_MONOTONIC);
    init();
    printf("# setup %s wall_ns=%" PRIu64 "\n", label, now(CLOCK_MONOTONIC) - start);
}

int main(int argc, char **argv)
{
    uint64_t seeds[16] = {997111, 997139, 997163};
    size_t nseeds = 0, count = 96;
    for (int i = 1; i < argc; i += 2) {
        if (i + 1 >= argc)
            fail("usage: stage [--count N] [--seed S ...]");
        uint64_t v = number(argv[i + 1]);
        if (!strcmp(argv[i], "--seed") && nseeds < sizeof(seeds) / sizeof(*seeds))
            seeds[nseeds++] = v;
        else if (!strcmp(argv[i], "--count") && v > 0 && v <= SIZE_MAX / sizeof(Sample)
                 && v <= SIZE_MAX / sizeof(Answer))
            count = (size_t)v;
        else
            fail("invalid option or count");
    }
    if (!nseeds) nseeds = 3;
    flint_set_num_threads(1);
    printf("# FLINT=%s GMP=%s bound=%d primes=%d rounds=%d word_bits=%zu threads=%d\n",
           FLINT_VERSION, gmp_version, BOUND, PRIME_COUNT, K_COUNT,
           sizeof(unsigned long) * CHAR_BIT, flint_get_num_threads());
    timed_init("shared-and-GMP-blocks", setup);
    timed_init("tree", tree_init);
    timed_init("limb", limb_init);
    timed_init("support-both", support_init);
    timed_init("multimod-both", multimod_init);
    uint64_t start = now(CLOCK_MONOTONIC);
    StageWork w;
    fmpz_factor_init(w.fac);
    fmpz_init(w.product);
    mpz_inits(w.scratch, w.primorial, NULL);
    mpz_set_ui(w.primorial, 1);
    for (int i = 0; i < PRIME_COUNT; ++i)
        mpz_mul_ui(w.primorial, w.primorial, primes[i]);
    printf("# setup shared-oracle-and-FLINT-output wall_ns=%" PRIu64 "\n", now(CLOCK_MONOTONIC) - start);
    Sample *s = calloc(count, sizeof(*s));
    Answer *out = calloc(count, sizeof(*out));
    if (!s || !out) fail("cannot allocate benchmark arrays");
    for (size_t i = 0; i < count; ++i) {
        mpz_init2(s[i].input.n, 2064);
        fmpz_init(s[i].input.fn);
        mpz_init(s[i].expected_cofactor);
        mpz_init2(out[i].residual, 2064);
    }
    selftest(&w, s, out);
    puts("# selftest 9 boundary cases passed for every method");
    puts("# result: seed bits panel method inputs median_wall_ns/input median_thread_ns/input FNV1a_input_bytes raw_wall_ns raw_thread_ns");
    const unsigned widths[] = {256, 1024, 2048};
    for (size_t j = 0; j < nseeds; ++j)
        for (size_t b = 0; b < sizeof(widths) / sizeof(*widths); ++b)
            for (int p = BROAD; p <= FULL_WIDTH; ++p)
                benchmark(&w, s, out, count, seeds[j], widths[b], (enum Population)p);
    for (size_t i = 0; i < count; ++i) {
        mpz_clear(s[i].input.n);
        fmpz_clear(s[i].input.fn);
        mpz_clear(s[i].expected_cofactor);
        mpz_clear(out[i].residual);
    }
    free(s); free(out);
    mpz_clears(w.scratch, w.primorial, NULL);
    fmpz_clear(w.product);
    fmpz_factor_clear(w.fac);
    tree_clear(); limb_clear(); support_clear(); multimod_clear();
    for (int i = 0; i < PRIME_COUNT; ++i)
        mpz_clear(prime_z[i]);
    flint_cleanup_master();
    return EXIT_SUCCESS;
}
