/* Single-thread complete factorization of generated two-limb integers. */
#define _POSIX_C_SOURCE 200809L
#include "experiment.h"
#include <flint/ulong_extras.h>
#include <errno.h>
#include <inttypes.h>
#include <stdio.h>
#include <string.h>
#include <time.h>

#if defined(BATCH104_MIX)
#ifndef BATCH104_QS
#error "BATCH104_MIX requires BATCH104_QS"
#endif
enum Method { NATIVE_FLINT, NATIVE_PARI, FIRST_TREE, METHOD_COUNT = FIRST_TREE + 6 };
static const char *const names[METHOD_COUNT] = {
    "FLINT", "PARI", "upstream-size-MPQS", "Edwards-default-MPQS", "four-curves-MPQS",
    "sixteen-curves-MPQS", "adaptive-width-prefix", "small-factor-aware-prefix"
};
static const int qs_tree_backends[METHOD_COUNT - FIRST_TREE] = {12, 14, 16, 17, 18, 19};
enum { MIX_MIN_BITS = 72, MIX_MAX_BITS = 104, MIX_WIDTHS = MIX_MAX_BITS - MIX_MIN_BITS + 1 };
#elif defined(BATCH104_QS)
enum Method { NATIVE_FLINT, NATIVE_PARI, FIRST_TREE, METHOD_COUNT = FIRST_TREE + 11 };
static const char *const names[METHOD_COUNT] = {
    "FLINT", "PARI", "classic-default", "Edwards-default", "Edwards-Buchstab-median",
    "YAFU-size-FLINT", "direct-MPQS", "YAFU-size-MPQS", "Buchstab-MPQS",
    "Edwards-default-MPQS", "one-curve-MPQS", "four-curves-MPQS", "sixteen-curves-MPQS"
};
static const int qs_tree_backends[METHOD_COUNT - FIRST_TREE] = {2, 3, 9, 10, 11, 12, 13, 14, 15, 16, 17};
#elif defined(BATCH104_ECM)
enum Method { NATIVE_FLINT, NATIVE_PARI, FIRST_TREE, METHOD_COUNT = FIRST_TREE + 10 };
static const char *const names[METHOD_COUNT] = {
    "FLINT", "PARI", "primorial-batch-FLINT", "primorial-batch-PARI",
    "classic-default", "Edwards-default", "Edwards-fixed24", "Edwards-fixed26",
    "Edwards-fixed29", "Edwards-fixed31", "Edwards-fixed32", "Edwards-Buchstab-median"
};
#else
enum Method { NATIVE_FLINT, NATIVE_PARI, NATIVE_TRIAL, SCALAR_FLINT,
              BATCH_FLINT, SCALAR_PARI, BATCH_PARI, SCALED_FLINT, SCALED_PARI,
              METHOD_COUNT };
static const char *const names[METHOD_COUNT] = {
    "FLINT", "PARI", "FLINT-trial-tail", "primorial-scalar-FLINT",
    "primorial-batch-FLINT", "primorial-scalar-PARI", "primorial-batch-PARI",
    "scaled-tree-FLINT", "scaled-tree-PARI"
};
#endif
enum { DIAGNOSTIC_PASSES = 4 };

typedef struct {
    Word *input, *residual;
    Factors *expected, *small, *output;
    size_t count;
} Panel;
typedef struct { uint64_t wall, cpu; } Time;

static void fail(const char *text)
{
    fprintf(stderr, "%s\n", text);
    exit(EXIT_FAILURE);
}

static uint64_t now(clockid_t clock)
{
    struct timespec t;
    if (clock_gettime(clock, &t)) fail("clock_gettime failed");
    return (uint64_t)t.tv_sec * UINT64_C(1000000000) + (uint64_t)t.tv_nsec;
}

#ifndef BATCH104_PROFILE_ECM
static Time start_time(void)
{
    Time t;
    t.wall = now(CLOCK_MONOTONIC);
    t.cpu = now(CLOCK_THREAD_CPUTIME_ID);
    return t;
}

static Time elapsed(Time start)
{
    Time t;
    t.cpu = now(CLOCK_THREAD_CPUTIME_ID) - start.cpu;
    t.wall = now(CLOCK_MONOTONIC) - start.wall;
    return t;
}
#endif

static uint64_t random_word(uint64_t *state)
{
    uint64_t z = (*state += UINT64_C(0x9e3779b97f4a7c15));
    z = (z ^ (z >> 30)) * UINT64_C(0xbf58476d1ce4e5b9);
    z = (z ^ (z >> 27)) * UINT64_C(0x94d049bb133111eb);
    return z ^ (z >> 31);
}

#ifdef BATCH104_MIX
static unsigned draw_width(uint64_t *state)
{
    /* Removing 2^64 mod MIX_WIDTHS words leaves equally many representatives. */
    const uint64_t reject_below = (UINT64_C(0) - MIX_WIDTHS) % MIX_WIDTHS;
    uint64_t value;
    do { value = random_word(state); } while (value < reject_below);
    return MIX_MIN_BITS + (unsigned)(value % MIX_WIDTHS);
}
#endif

static Word draw_uniform(unsigned bits, uint64_t *state)
{
    uint64_t lo = random_word(state);
    Word raw = ((Word)random_word(state) << 64) | lo;
    Word top = (Word)1 << (bits - 1);
    return top | (raw & (top - 1));
}

static uint64_t draw_prime(unsigned bits, uint64_t *state)
{
    uint64_t p, top = UINT64_C(1) << (bits - 1);
    do {
        p = top | 1 | (random_word(state) & (top - 1));
    } while (!n_is_prime(p));
    return p;
}

static Word draw_triple(unsigned bits, uint64_t *state)
{
    Word n;
    do {
        n = 1;
        for (unsigned j = 0; j < 3; ++j)
            n *= draw_prime(bits / 3 + (j < bits % 3), state);
    } while (n < ((Word)1 << (bits - 1)));
    return n;
}

static void fail_input(const char *message, Word n)
{
    fprintf(stderr, "%s at 0x%" PRIx64 "%016" PRIx64 "\n",
            message, (uint64_t)(n >> 64), (uint64_t)n);
    exit(EXIT_FAILURE);
}

static void certify(Word n, const Factors *f)
{
    Word rem = n;
    if (f->count > PRIME_SLOTS) fail_input("invalid number of factors", n);
    for (unsigned i = 0; i < f->count; ++i) {
        Word p = f->prime[i];
        if (p < 2 || !f->exp[i] || f->exp[i] > 104 || !prove_prime(p))
            fail_input("reference factor not certified", n);
        for (unsigned j = 0; j < i; ++j)
            if (p == f->prime[j]) fail_input("repeated reference entry", n);
        for (unsigned k = 0; k < f->exp[i]; ++k) {
            if (rem % p) fail_input("reference product mismatch", n);
            rem /= p;
        }
    }
    if (rem != 1) fail_input("reference omitted cofactor", n);
}

static void check(const Panel *p, const char *method)
{
    for (size_t i = 0; i < p->count; ++i) {
        const Factors *a = &p->output[i], *b = &p->expected[i];
        if (a->count != b->count) fail_input(method, p->input[i]);
        uint32_t matched = 0;
        for (unsigned j = 0; j < a->count; ++j) {
            unsigned k = 0;
            while (k < b->count && b->prime[k] != a->prime[j]) ++k;
            if (k == b->count || b->exp[k] != a->exp[j] ||
                (matched & (UINT32_C(1) << k)))
                fail_input(method, p->input[i]);
            matched |= UINT32_C(1) << k;
        }
    }
}

#ifdef BATCH104_ECM
static unsigned word_bits(Word n)
{
    uint64_t hi = (uint64_t)(n >> 64);
    return hi ? (unsigned)(128 - __builtin_clzll(hi)) :
                (unsigned)(64 - __builtin_clzll((uint64_t)n));
}

static double histogram_median(const size_t bins[105], size_t count)
{
    size_t left = (count - 1) / 2, right = count / 2, seen = 0;
    unsigned a = 0;
    for (unsigned b = 1; b <= 104; ++b) {
        seen += bins[b];
        if (!a && seen > left) a = b;
        if (seen > right) return 0.5 * (a + b);
    }
    fail("inconsistent factor-width histogram");
    return 0;
}

/* Assess the first large composite cofactor only. The reference factorization
   is already certified; its factors are never exposed to a contestant. */
static void report_forecast(const Panel *p, uint64_t seed, unsigned bits, int triples,
                            uint64_t digest)
{
    size_t actual_hist[105] = {0}, predicted_hist[105] = {0};
    size_t count = 0, near = 0, covered = 0;
    double error_sum = 0;
    for (size_t i = 0; i < p->count; ++i) {
        Word r = p->residual[i];
        if (r <= UINT64_MAX) continue;
        Word least = r;
        const Factors *f = &p->expected[i];
        for (unsigned j = 0; j < f->count; ++j) {
            Word q = f->prime[j];
            if (q > SMALL_BOUND && q < least) least = q;
        }
        if (r == least) continue;
        unsigned actual = word_bits(least), predicted = buchstab_target(word_bits(r));
        if (!predicted || predicted > 104) fail("invalid model width");
        ++count;
        ++actual_hist[actual];
        ++predicted_hist[predicted];
        int delta = (int)predicted - (int)actual;
        error_sum += (double)delta;
        near += delta >= -2 && delta <= 2;
        covered += delta >= 0;
    }
    printf("forecast\t%" PRIu64 "\t%u\t%s\t%zu\t%zu", seed, bits,
           triples ? "three-prime" : "uniform", p->count, count);
    if (count) {
        printf("\t%.1f\t%.1f\t%.4f\t%.6f\t%.6f", histogram_median(actual_hist, count),
               histogram_median(predicted_hist, count), error_sum / (double)count,
               (double)near / (double)count, (double)covered / (double)count);
    } else {
        fputs("\tNA\tNA\tNA\tNA\tNA", stdout);
    }
    printf("\t%016" PRIx64 "\n", digest);
}
#endif

static uint64_t prepare(Panel *p, uint64_t seed, unsigned bits, int triples)
{
    uint64_t digest = UINT64_C(14695981039346656037);
    uint64_t state = seed ^ ((uint64_t)bits << 32) ^ (uint64_t)triples;
    size_t wide = 0, composite = 0, units = 0, unchanged = 0;
#ifdef BATCH104_MIX
    size_t width_histogram[MIX_WIDTHS] = {0};
#endif
    for (size_t i = 0; i < p->count; ++i) {
        unsigned input_bits = bits;
#ifdef BATCH104_MIX
        if (!input_bits) input_bits = draw_width(&state);
        ++width_histogram[input_bits - MIX_MIN_BITS];
#endif
        Word n = triples ? draw_triple(input_bits, &state) : draw_uniform(input_bits, &state);
        if ((n >> (input_bits - 1)) != 1) fail("incorrect panel bit length");
        p->input[i] = n;
        Factors *f = &p->expected[i], *small = &p->small[i];
        f->count = small->count = 0;
        back_factor(n, f, 0);
        certify(n, f);
        Word r = n;
        unsigned remaining_copies = 0, all_copies = 0;
        for (unsigned j = 0; j < f->count; ++j) {
            Word q = f->prime[j];
            unsigned e = f->exp[j];
            all_copies += e;
            if (q <= SMALL_BOUND) {
                factor_add(small, q, e);
                for (unsigned k = 0; k < e; ++k) r /= q;
            } else {
                remaining_copies += e;
            }
        }
        if (triples && all_copies != 3) fail("incorrect three-prime construction");
        p->residual[i] = r;
        wide += r > UINT64_MAX;
        composite += remaining_copies > 1;
        units += r == 1;
        unchanged += r == n;
        for (unsigned j = 0; j < 16; ++j)
            digest = (digest ^ (uint8_t)(n >> (8 * j))) * UINT64_C(1099511628211);
    }
#ifdef BATCH104_MIX
    printf("width-histogram\t%" PRIu64 "\t%u\t%s\t%zu\t%016" PRIx64 "\t",
           seed, bits, triples ? "three-prime" : "uniform", p->count, digest);
    for (unsigned b = 0; b < MIX_WIDTHS; ++b)
        printf("%s%zu", b ? "," : "", width_histogram[b]);
    putchar('\n');
#endif
    printf("residual\t%" PRIu64 "\t%u\t%s\t%zu\t%zu\t%zu\t%zu\t%zu\t%016" PRIx64 "\n",
           seed, bits, triples ? "three-prime" : "uniform", p->count,
           wide, composite, units, unchanged, digest);
#ifdef BATCH104_ECM
    report_forecast(p, seed, bits, triples, digest);
#endif
    fflush(stdout);
    return digest;
}

static void run(enum Method method, Panel *p)
{
    /* Each append-capable API receives empty slots. Charge initialization
       and all caller-visible outputs equally, including native wrappers. */
    for (size_t i = 0; i < p->count; ++i) p->output[i].count = 0;
    if (method == NATIVE_FLINT || method == NATIVE_PARI) {
        for (size_t i = 0; i < p->count; ++i)
            back_factor(p->input[i], &p->output[i], method == NATIVE_PARI);
#ifdef BATCH104_ECM
    } else {
#ifdef BATCH104_QS
        int backend = qs_tree_backends[method - FIRST_TREE];
#else
        int backend = (int)method - FIRST_TREE;
#endif
        batch_factor(p->input, p->output, p->count, 1, backend);
#else
    } else if (method == NATIVE_TRIAL) {
        for (size_t i = 0; i < p->count; ++i)
            back_trial(p->input[i], &p->output[i]);
    } else {
        int mode = method >= SCALED_FLINT ? 2 : method == BATCH_FLINT || method == BATCH_PARI;
        int pari = method == SCALAR_PARI || method == BATCH_PARI || method == SCALED_PARI;
        batch_factor(p->input, p->output, p->count, mode, pari);
#endif
    }
}

#ifdef BATCH104_PROFILE_ECM
static void benchmark(Panel *p, uint64_t seed, unsigned bits, int triples)
{
    uint64_t hash = prepare(p, seed, bits, triples);
    for (unsigned m = 0; m < METHOD_COUNT; ++m) {
        memset(ecm_events, 0, sizeof(ecm_events));
        memset(p->output, 0xff, p->count * sizeof(*p->output));
        run((enum Method)m, p);
        check(p, names[m]);
        printf("profile\t%" PRIu64 "\t%u\t%s\t%s\t%zu\t%016" PRIx64,
               seed, bits, triples ? "three-prime" : "uniform", names[m], p->count, hash);
        for (unsigned b = 0; b < 4; ++b) {
            const EcmEvents *e = &ecm_events[b];
            if (e->attempts != e->splits + e->fallbacks) fail("ECM counter mismatch");
            printf("\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64,
                   e->attempts, e->splits, e->fallbacks);
        }
        putchar('\n');
    }
    fflush(stdout);
}
#else
static double median(const uint64_t *v, unsigned n, size_t count)
{
    uint64_t a[METHOD_COUNT];
    if (!n || n > METHOD_COUNT) fail("invalid median size");
    memcpy(a, v, n * sizeof(*a));
    for (unsigned i = 1; i < n; ++i) {
        uint64_t x = a[i];
        unsigned j = i;
        while (j && a[j - 1] > x) { a[j] = a[j - 1]; --j; }
        a[j] = x;
    }
    return (0.5 * (double)a[(n - 1) / 2] + 0.5 * (double)a[n / 2]) / (double)count;
}

static void report(const char *kind, const char *method, const Time *times, unsigned n,
                   uint64_t seed, unsigned bits, int triples, size_t count, uint64_t hash)
{
    uint64_t wall[METHOD_COUNT], cpu[METHOD_COUNT];
    for (unsigned i = 0; i < n; ++i) { wall[i] = times[i].wall; cpu[i] = times[i].cpu; }
    printf("%s\t%" PRIu64 "\t%u\t%s\t%s\t%zu\t%.3f\t%.3f\t%016" PRIx64,
           kind, seed, bits, triples ? "three-prime" : "uniform", method, count,
           median(wall, n, count), median(cpu, n, count), hash);
    for (unsigned clock = 0; clock < 2; ++clock) {
        putchar('\t');
        for (unsigned i = 0; i < n; ++i)
            printf("%s%" PRIu64, i ? "," : "", clock == 0 ? wall[i] : cpu[i]);
    }
    putchar('\n');
}

static void benchmark(Panel *p, uint64_t seed, unsigned bits, int triples)
{
    uint64_t hash = prepare(p, seed, bits, triples);
    Time times[METHOD_COUNT][METHOD_COUNT], tails[2][DIAGNOSTIC_PASSES];
    for (int pass = -1; pass < METHOD_COUNT; ++pass) {
        for (unsigned j = 0; j < METHOD_COUNT; ++j) {
            unsigned m = (j + (pass < 0 ? 0 : (unsigned)pass)) % METHOD_COUNT;
            memset(p->output, 0xff, p->count * sizeof(*p->output));
            Time t = start_time();
            run((enum Method)m, p);
            t = elapsed(t);
            check(p, names[m]);
            if (pass >= 0) times[m][pass] = t;
        }
    }
    for (unsigned m = 0; m < METHOD_COUNT; ++m)
        report("result", names[m], times[m], METHOD_COUNT, seed, bits, triples, p->count, hash);
    fflush(stdout);
    for (int pass = -1; pass < DIAGNOSTIC_PASSES; ++pass) {
        for (unsigned j = 0; j < 2; ++j) {
            unsigned m = (j + (pass < 0 ? 0 : (unsigned)pass)) % 2;
            /* This deliberately supplies the correct small factors for free.
               The tail still constructs and returns the full decomposition. */
            memcpy(p->output, p->small, p->count * sizeof(*p->output));
            Time t = start_time();
            for (size_t i = 0; i < p->count; ++i)
                back_rough(p->residual[i], &p->output[i], (int)m);
            t = elapsed(t);
            check(p, names[m]);
            if (pass >= 0) tails[m][pass] = t;
        }
    }
    for (unsigned m = 0; m < 2; ++m)
        report("diagnostic-tail", names[m], tails[m], DIAGNOSTIC_PASSES, seed, bits,
               triples, p->count, hash);
    fflush(stdout);
}
#endif

static uint64_t parse_number(const char *text)
{
    if (*text < '0' || *text > '9') fail("expected unsigned integer");
    errno = 0;
    char *end;
    uintmax_t x = strtoumax(text, &end, 10);
    if (errno || *end || x > UINT64_MAX) fail("invalid unsigned integer");
    return (uint64_t)x;
}

int main(int argc, char **argv)
{
#if defined(BATCH104_MIX)
    uint64_t seeds[32] = {104123, 104147, 104161};
#elif defined(BATCH104_QS)
    uint64_t seeds[32] = {104089, 104101, 104113};
#elif defined(BATCH104_ECM)
    uint64_t seeds[32] = {104059, 104071, 104083};
#else
    uint64_t seeds[32] = {104021, 104033, 104047};
#endif
    unsigned nseeds = 0, width = 0;
    int cohort = -1;
#ifdef BATCH104_MIX
    size_t count = 256;
#else
    size_t count = 128;
#endif
    for (int i = 1; i < argc; i += 2) {
        if (i + 1 == argc) fail("missing option value");
        const char *arg = argv[i + 1];
        if (!strcmp(argv[i], "--seed") && nseeds < sizeof(seeds) / sizeof(*seeds)) {
            seeds[nseeds++] = parse_number(arg);
        } else if (!strcmp(argv[i], "--count")) {
            uint64_t n = parse_number(arg);
            if (!n || n > SIZE_MAX / sizeof(Factors)) fail("invalid panel size");
            count = (size_t)n;
        } else if (!strcmp(argv[i], "--bits")) {
            uint64_t n = parse_number(arg);
#ifdef BATCH104_MIX
            if (n < MIX_MIN_BITS || n > MIX_MAX_BITS) fail("expected a width from 72 to 104 bits");
#else
            if (n != 72 && n != 88 && n != 104) fail("expected 72, 88 or 104 bits");
#endif
            width = (unsigned)n;
        } else if (!strcmp(argv[i], "--panel") && !strcmp(arg, "uniform")) {
            cohort = 0;
        } else if (!strcmp(argv[i], "--panel") && !strcmp(arg, "three-prime")) {
            cohort = 1;
        } else {
            fail("usage: bench [--count N] [--seed S ...] [--bits N] [--panel uniform|three-prime]");
        }
    }
    if (!nseeds) nseeds = 3;
    uint64_t start = now(CLOCK_MONOTONIC);
    back_init();
    uint64_t native_ns = now(CLOCK_MONOTONIC) - start;
    start = now(CLOCK_MONOTONIC);
    batch_init();
    uint64_t batch_ns = now(CLOCK_MONOTONIC) - start;
#ifdef BATCH104_QS
    start = now(CLOCK_MONOTONIC);
    qs_init();
    printf("# mpqs_setup_ns=%" PRIu64 " (includes initialization of both scalar sieve contexts)\n",
           now(CLOCK_MONOTONIC) - start);
#endif
    printf("# FLINT=%s GMP=%s threads=%d native_setup_ns=%" PRIu64
           " batch_setup_ns=%" PRIu64 " batch_owned_bytes=%zu B=%d\n",
           FLINT_VERSION, gmp_version, flint_get_num_threads(), native_ns,
           batch_ns, batch_owned_bytes(), SMALL_BOUND);
    if (flint_get_num_threads() != 1) fail("single-thread FLINT required");
    puts("# input hash: FNV1a over 16 little-endian bytes per integer");
#ifdef BATCH104_MIX
    puts("# width-histogram: seed bits panel inputs input_hash frequencies_for_widths_72_through_104 (bits=0 for mixed widths)");
#endif
    puts("# residual: seed bits panel inputs residual_gt_64_bits residual_composite residual_one unchanged input_hash");
#ifdef BATCH104_ECM
    puts("# forecast: seed bits panel inputs composite_residual_gt_64_bits actual_median_bits predicted_median_bits mean_predicted_minus_actual_bits fraction_within_2_bits fraction_actual_le_predicted input_hash");
#endif
#ifdef BATCH104_PROFILE_ECM
    puts("# profile: seed bits panel method inputs input_hash word_attempts word_splits word_FLINT_fallbacks b65_80_attempts b65_80_splits b65_80_FLINT_fallbacks b81_96_attempts b81_96_splits b81_96_FLINT_fallbacks b97_104_attempts b97_104_splits b97_104_FLINT_fallbacks");
    puts("# one untimed pass per method; event counts refer only to recursive calls inside ecm_rough");
#else
    puts("# result/diagnostic-tail: seed bits panel method inputs median_wall_ns/input median_thread_ns/input input_hash raw_wall_ns raw_thread_ns");
    printf("# result: %d timed rotations after warm-up. diagnostic-tail: four alternating passes with known small factors supplied free outside timing.\n", METHOD_COUNT);
#endif
    Panel p = {calloc(count, sizeof(Word)), calloc(count, sizeof(Word)),
               calloc(count, sizeof(Factors)), calloc(count, sizeof(Factors)),
               calloc(count, sizeof(Factors)), count};
    if (!p.input || !p.residual || !p.expected || !p.small || !p.output) fail("allocation failed");
#ifdef BATCH104_MIX
    const unsigned widths[] = {width};
#else
    const unsigned widths[] = {72, 88, 104};
#endif
    for (unsigned s = 0; s < nseeds; ++s)
        for (size_t j = 0; j < sizeof(widths) / sizeof(*widths); ++j)
            for (int c = 0; c < 2; ++c)
                if ((!width || width == widths[j]) && (cohort < 0 || cohort == c))
                    benchmark(&p, seeds[s], widths[j], c);
    printf("# batch_owned_bytes_after_queries=%zu\n", batch_owned_bytes());
    free(p.output); free(p.small); free(p.expected); free(p.residual); free(p.input);
#ifdef BATCH104_QS
    qs_clear();
#endif
    proof_clear(); batch_clear(); back_clear();
    return 0;
}
