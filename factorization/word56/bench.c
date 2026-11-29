/* Complete factorizations of generated 40-, 48- and 56-bit inputs. */
#define _POSIX_C_SOURCE 200809L
#include <flint/ulong_extras.h>
#include <errno.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "profile.h"

#ifdef WORD56_PROFILE
struct word56_counts word56_counts;
#endif

void ref_init(void);
void ref_clear(void);
void ref_flint(uint64_t n, n_factor_t *out);
void ref_pari(uint64_t n, n_factor_t *out);
void front_init(void);
size_t front_bytes(void);
void front_factor(uint64_t n, n_factor_t *out, int mode);
#ifdef WORD56_BAND
void band_init(void);
size_t band_bytes(void);
void band_clear(void);
#endif
static const char *const names[] = {
    "FLINT", "PARI", "Brent", "SQUFOF", "pminus-baseline", "pminus-recovery", "Lucas-order-Brent"
#ifdef WORD56_BAND
    , "scalar-interval", "product-interval", "YAFU-microECM-Brent",
    "product-interval-certified", "scalar-interval-certified"
#ifdef WORD56_EDW
    , "YAFU-Edwards-Brent"
#ifdef WORD56_MIX
    , "original-width-route", "residual-width-route", "interval-Edwards-route"
#endif
#endif
#endif
};
enum { METHODS = sizeof(names)/sizeof(*names) };
typedef struct { uint64_t n; n_factor_t certified; } Sample;

static void fail(const char *message)
{
    fprintf(stderr, "%s\n", message);
    exit(EXIT_FAILURE);
}

static uint64_t now(clockid_t which)
{
    struct timespec t;
    if (clock_gettime(which, &t)) fail("clock_gettime failed");
    return (uint64_t)t.tv_sec * UINT64_C(1000000000) + (uint64_t)t.tv_nsec;
}

static uint64_t random_word(uint64_t *state)
{
    uint64_t x = (*state += UINT64_C(0x9e3779b97f4a7c15));
    x = (x ^ (x >> 30)) * UINT64_C(0xbf58476d1ce4e5b9);
    x = (x ^ (x >> 27)) * UINT64_C(0x94d049bb133111eb);
    return x ^ (x >> 31);
}

static uint64_t draw_word(unsigned bits, uint64_t *state)
{
    uint64_t top = UINT64_C(1) << (bits - 1);
    return top | (random_word(state) & (top - 1));
}

#ifdef WORD56_MIX
static unsigned draw_width(uint64_t *state)
{
    /* Accept a multiple of 17 equally likely words. */
    const uint64_t cut = (UINT64_C(0) - 17) % 17;
    uint64_t u;
    do { u = random_word(state); } while (u < cut);
    return 40 + (unsigned)(u % 17);
}
#endif

static uint64_t draw_prime(unsigned bits, uint64_t *state)
{
    uint64_t candidate;
    do {
        candidate = draw_word(bits, state) | 1;
    } while (!n_is_prime(candidate));
    return candidate;
}

static uint64_t draw_triple(unsigned bits, uint64_t *state)
{
    uint64_t n;
    do {
        n = 1;
        for (unsigned j = 0; j < 3; ++j)
            n *= draw_prime(bits / 3 + (j < bits % 3), state);
    } while (n < (UINT64_C(1) << (bits - 1)));
    return n;
}

static uint64_t pow_mod(uint64_t a, uint64_t e, uint64_t p)
{
    uint64_t result = 1;
    while (e) {
        if (e & 1) result = (uint64_t)((__uint128_t)result * a % p);
        e >>= 1;
        if (e) a = (uint64_t)((__uint128_t)a * a % p);
    }
    return result;
}

/* The least strong pseudoprime to these 12 bases exceeds 2^64.
   Sorenson and Webster, Math. Comp. 86, doi:10.1090/mcom/3134. */
static int certified_prime(uint64_t n)
{
    static const unsigned char bases[] = {2,3,5,7,11,13,17,19,23,29,31,37};
    if (n < 2) return 0;
    for (size_t i = 0; i < sizeof(bases); ++i) {
        if (n % bases[i] == 0) return n == bases[i];
    }
    unsigned twos = (unsigned)__builtin_ctzll(n - 1);
    uint64_t d = (n - 1) >> twos;
    for (size_t i = 0; i < sizeof(bases); ++i) {
        uint64_t x = pow_mod(bases[i], d, n);
        if (x == 1 || x == n - 1) continue;
        for (unsigned j = 1; j < twos && x != n - 1; ++j)
            x = (uint64_t)((__uint128_t)x * x % n);
        if (x != n - 1) return 0;
    }
    return 1;
}

static int valid_factorization(uint64_t n, const n_factor_t *f)
{
    if (f->num < 0 || f->num > FLINT_MAX_FACTORS_IN_LIMB) return 0;
    for (int j = 0; j < f->num; ++j) {
        uint64_t p = f->p[j];
        if (!certified_prime(p) || f->exp[j] < 1 || f->exp[j] > 56) return 0;
        for (int k = 0; k < j; ++k)
            if (f->p[k] == p) return 0;
        for (int k = 0; k < f->exp[j]; ++k) {
            if (n % p) return 0;
            n /= p;
        }
    }
    return n == 1;
}

/* A one-to-one match handles arbitrary output order and rejects duplicates. */
static int same_set(const n_factor_t *a, const n_factor_t *b)
{
    if (a->num != b->num) return 0;
    unsigned used = 0;
    for (int j = 0; j < a->num; ++j) {
        int k = 0;
        while (k < b->num && a->p[j] != b->p[k]) ++k;
        if (k == b->num || a->exp[j] != b->exp[k] || (used & (1u << k)))
            return 0;
        used |= 1u << k;
    }
    return 1;
}

static void run(unsigned id, const Sample *input, n_factor_t *out, size_t count)
{
    if (id < 2) {
        void (*reference)(uint64_t, n_factor_t *) = id == 0 ? ref_flint : ref_pari;
        for (size_t i = 0; i < count; ++i) reference(input[i].n, out + i);
    } else {
        for (size_t i = 0; i < count; ++i)
            front_factor(input[i].n, out + i, (int)id - 2);
    }
}

static void check(const Sample *input, const n_factor_t *out, size_t count, unsigned id)
{
    for (size_t i = 0; i < count; ++i) {
        if (!same_set(out + i, &input[i].certified)) {
            fprintf(stderr, "%s failed at n=%" PRIu64 "\n", names[id], input[i].n);
            exit(EXIT_FAILURE);
        }
    }
}

static void certify(Sample *s)
{
    ref_flint(s->n, &s->certified);
    if (!valid_factorization(s->n, &s->certified)) {
        fprintf(stderr, "invalid reference for n=%" PRIu64 "\n", s->n);
        exit(EXIT_FAILURE);
    }
}

static void smoke(void)
{
    const uint64_t tests[] = {
        1, 2, 3, 49, 97, 561, 3215031751, UINT64_C(341550071728321),
        UINT64_C(1)<<55, UINT64_C(72057594037927935),
        UINT64_C(65537)*65537, UINT64_C(65537)*65537*65537
    };
    if (certified_prime(UINT64_C(341550071728321)) || !certified_prime(65537))
        fail("primality oracle self-test failed");
    for (size_t i = 0; i < sizeof(tests)/sizeof(*tests); ++i) {
        Sample s = {.n = tests[i]};
        certify(&s);
        for (unsigned k = 0; k < METHODS; ++k) {
            n_factor_t out;
            run(k, &s, &out, 1);
            check(&s, &out, 1, k);
        }
    }
}

#ifndef WORD56_PROFILE
static double median_ns(const uint64_t *times, size_t count)
{
    uint64_t a[METHODS];
    memcpy(a, times, sizeof(a));
    for (unsigned i = 1; i < METHODS; ++i) {
        uint64_t x = a[i];
        unsigned j = i;
        while (j && a[j - 1] > x) {
            a[j] = a[j - 1];
            --j;
        }
        a[j] = x;
    }
    if (METHODS % 2) return (double)a[METHODS/2] / (double)count;
    return (0.5 * (double)a[METHODS/2 - 1] + 0.5 * (double)a[METHODS/2]) / (double)count;
}

static void print_raw(const uint64_t *times)
{
    for (unsigned i = 0; i < METHODS; ++i)
        printf("%s%" PRIu64, i ? "," : "", times[i]);
}
#else
static void report_counts(uint64_t seed, unsigned bits, unsigned triples,
                          unsigned method, size_t count, uint64_t digest)
{
    const struct word56_counts *c = &word56_counts;
    uint64_t early_hits = c->ordinary_hits + c->recovery_hits;
#ifdef WORD56_BAND
    early_hits += c->band_hits + c->ecm_hits;
    if (c->band_hits > c->band_calls || c->ecm_hits > c->ecm_calls ||
        c->direct_prime_pairs > c->split_calls ||
        (c->inherited_band_skips && method != 10 && method != 11 && method < 13))
        fail("inconsistent interval or ECM counters");
#endif
    if (c->split_calls != c->brent_calls + c->squfof_calls + early_hits ||
        c->brent_calls + c->squfof_calls != c->brent_hits + c->squfof_hits + c->fallback_calls ||
        c->recovery_hits > c->saturations ||
        c->saturations + c->ordinary_hits > c->scalar_attempts + c->lucas_attempts)
        fail("inconsistent split counters");
    printf("profile\t%" PRIu64 "\t%u\t%s\t%s\t%zu\t%016" PRIx64,
           seed, bits, triples ? "three-prime" : "uniform", names[method], count, digest);
    uint64_t values[] = {
        c->split_calls, c->scalar_attempts, c->lucas_attempts, c->ordinary_hits,
        c->saturations, c->recovery_hits, c->brent_calls, c->brent_hits,
        c->squfof_calls, c->squfof_hits, c->fallback_calls
#ifdef WORD56_BAND
        , c->band_calls, c->band_hits, c->ecm_calls, c->ecm_hits,
        c->inherited_band_skips, c->direct_prime_pairs
#endif
    };
    for (size_t j = 0; j < sizeof(values)/sizeof(*values); ++j)
        printf("\t%" PRIu64, values[j]);
    putchar('\n');
}
#endif

static void panel(unsigned bits, unsigned triples, uint64_t seed, size_t count,
                  Sample *input, n_factor_t *out)
{
    uint64_t state = seed ^ ((uint64_t)bits << 32) ^ triples;
    uint64_t digest = UINT64_C(14695981039346656037);
#ifdef WORD56_MIX
    size_t width_counts[17] = {0};
#endif
    for (size_t i = 0; i < count; ++i) {
#ifdef WORD56_MIX
        unsigned width = draw_width(&state);
        ++width_counts[width - 40];
#else
        unsigned width = bits;
#endif
        input[i].n = triples ? draw_triple(width, &state) : draw_word(width, &state);
        if ((input[i].n >> (width - 1)) != 1) fail("wrong input bit length");
        certify(&input[i]);
        if (triples) {
            int degree = 0;
            for (int j = 0; j < input[i].certified.num; ++j) degree += input[i].certified.exp[j];
            if (degree != 3) fail("generator did not produce three prime factors");
        }
        for (unsigned j = 0; j < 8; ++j)
            digest = (digest ^ ((input[i].n >> (8*j)) & 255)) * UINT64_C(1099511628211);
    }
#ifdef WORD56_MIX
    printf("# width_counts seed=%" PRIu64 " panel=%s bits40_to_56=", seed,
           triples ? "three-prime" : "uniform");
    for (unsigned j = 0; j < 17; ++j) printf("%s%zu", j ? "," : "", width_counts[j]);
    putchar('\n');
#endif
#ifdef WORD56_PROFILE
    for (unsigned k = 0; k < METHODS; ++k) {
        memset(&word56_counts, 0, sizeof(word56_counts));
        memset(out, 0xff, count * sizeof(*out));
        run(k, input, out, count);
        check(input, out, count, k);
        report_counts(seed, bits, triples, k, count, digest);
    }
#else
    uint64_t wall[METHODS][METHODS], cpu[METHODS][METHODS];
    for (int pass = -1; pass < METHODS; ++pass) {
        for (unsigned slot = 0; slot < METHODS; ++slot) {
            unsigned k = (slot + (pass < 0 ? 0 : (unsigned)pass)) % METHODS;
            /* Poison outside timing to catch methods leaving stale valid records. */
            memset(out, 0xff, count * sizeof(*out));
            uint64_t start = now(CLOCK_MONOTONIC);
            uint64_t thread = now(CLOCK_THREAD_CPUTIME_ID);
            run(k, input, out, count);
            uint64_t thread_elapsed = now(CLOCK_THREAD_CPUTIME_ID) - thread;
            uint64_t elapsed = now(CLOCK_MONOTONIC) - start;
            if (pass >= 0) {
                wall[k][pass] = elapsed;
                cpu[k][pass] = thread_elapsed;
            }
            check(input, out, count, k);
        }
    }
    for (unsigned k = 0; k < METHODS; ++k) {
        printf("result\t%" PRIu64 "\t%u\t%s\t%s\t%zu\t%.3f\t%.3f\t%016" PRIx64 "\t",
               seed, bits, triples ? "three-prime" : "uniform", names[k], count,
               median_ns(wall[k], count), median_ns(cpu[k], count), digest);
        print_raw(wall[k]); putchar('\t'); print_raw(cpu[k]); putchar('\n');
    }
#endif
    fflush(stdout);
}

static uint64_t number(const char *text)
{
    char *end;
    if (*text < '0' || *text > '9') fail("expected unsigned integer");
    errno = 0;
    uintmax_t v = strtoumax(text, &end, 10);
    if (errno || *end || v > UINT64_MAX) fail("invalid unsigned integer");
    return (uint64_t)v;
}

int main(int argc, char **argv)
{
#ifdef WORD56_MIX
    size_t count = 8192;
    uint64_t seeds[32] = {560231, 560257, 560281};
    const unsigned panel_widths[] = {0}; /* zero denotes the 40..56 mixture */
#else
    size_t count = 2048;
    uint64_t seeds[32] = {560101, 560123, 560149};
    const unsigned panel_widths[] = {40, 48, 56};
#endif
    size_t nseeds = 0;
    for (int i = 1; i < argc; i += 2) {
        if (i + 1 == argc) fail("usage: bench [--count N] [--seed S ...]");
        uint64_t n = number(argv[i + 1]);
        if (!strcmp(argv[i], "--count") && n && n <= SIZE_MAX/sizeof(Sample))
            count = (size_t)n;
        else if (!strcmp(argv[i], "--seed") && nseeds < sizeof(seeds)/sizeof(*seeds))
            seeds[nseeds++] = n;
        else fail("invalid option");
    }
    if (!nseeds) nseeds = 3;
    flint_set_num_threads(1);
    uint64_t start = now(CLOCK_MONOTONIC);
    ref_init();
    uint64_t ref_setup = now(CLOCK_MONOTONIC) - start;
    start = now(CLOCK_MONOTONIC);
    front_init();
    uint64_t front_setup = now(CLOCK_MONOTONIC) - start;
    printf("# FLINT=%s threads=%d reference_setup_ns=%" PRIu64
           " front_setup_ns=%" PRIu64 " front_table_bytes=%zu\n",
           FLINT_VERSION, flint_get_num_threads(), ref_setup, front_setup, front_bytes());
#ifdef WORD56_BAND
    start = now(CLOCK_MONOTONIC);
    band_init();
    printf("# band_setup_ns=%" PRIu64 " band_table_bytes=%zu\n",
           now(CLOCK_MONOTONIC) - start, band_bytes());
#endif
    smoke();
    printf("# selftest passed: 12 edge inputs, %d methods\n", METHODS);
    for (unsigned k = 0; k < METHODS; ++k)
        printf("# method_id=%u name=%s\n", k, names[k]);
#ifdef WORD56_MIX
    puts("# bits=0 denotes a uniform mixture of exact bit widths 40..56 inclusive");
#endif
#ifdef WORD56_PROFILE
    puts("# one untimed pass per method; external library internals are opaque");
    puts("# fields: seed bits panel method inputs input_fnv64_le split_calls scalar_attempts lucas_attempts ordinary_hits saturations recovery_hits brent_calls brent_hits squfof_calls squfof_hits fallback_calls"
#ifdef WORD56_BAND
         " band_calls band_hits ecm_calls ecm_hits inherited_band_skips direct_prime_pairs"
#endif
    );
#else
    printf("# raw sample r uses rotation r, method_id k runs in slot (k-r) mod %d\n", METHODS);
    puts("# fields: seed bits panel method inputs median_wall_ns/input median_thread_ns/input input_fnv64_le raw_wall_ns raw_thread_ns");
#endif
    Sample *input = calloc(count, sizeof(*input));
    n_factor_t *out = calloc(count, sizeof(*out));
    if (!input || !out) fail("allocation failed");
    for (size_t s = 0; s < nseeds; ++s)
        for (size_t width = 0; width < sizeof(panel_widths)/sizeof(*panel_widths); ++width)
            for (unsigned triples = 0; triples <= 1; ++triples)
                panel(panel_widths[width], triples, seeds[s], count, input, out);
    free(out);
    free(input);
#ifdef WORD56_BAND
    band_clear();
#endif
    ref_clear();
    flint_cleanup_master();
    return 0;
}
