#define _POSIX_C_SOURCE 200809L

#include "factor24.h"

#include <errno.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#ifdef HAVE_FLINT
#include <flint/ulong_extras.h>
#define METHOD_COUNT (F24_COUNT + 1)
#else
#define METHOD_COUNT F24_COUNT
#endif

enum { MAX_FACTORS = 24, ROUNDS = 9, PRIME_LIMIT = 4096 };

typedef struct {
    uint32_t factors[MAX_FACTORS];
    unsigned count;
} Factorization;

typedef enum { UNIFORM, PRIME, BALANCED, PANEL_COUNT } Panel;

static const char *const panels[] = {"uniform", "prime", "balanced-semiprime"};
static uint32_t small_primes[PRIME_LIMIT];
static size_t prime_count, first_12bit_prime;

static const char *method_name(int method)
{
#ifdef HAVE_FLINT
    if (method == F24_COUNT)
        return "FLINT-n_factor";
#endif
    return f24_names[method];
}

/* Used for panel generation and the independent answer, outside the timer. */
static void init_reference(void)
{
    unsigned char composite[PRIME_LIMIT] = {0};
    for (uint32_t p = 2; p < PRIME_LIMIT; ++p) {
        if (composite[p])
            continue;
        if (p < PRIME_LIMIT / 2)
            ++first_12bit_prime;
        small_primes[prime_count++] = p;
        for (uint32_t j = p * p; j < PRIME_LIMIT; j += p)
            composite[j] = 1;
    }
}

static void reference_factor(uint32_t n, Factorization *answer)
{
    answer->count = 0;
    for (size_t i = 0; i < prime_count; ++i) {
        uint32_t p = small_primes[i];
        if (p * p > n)
            break;
        while (n % p == 0) {
            answer->factors[answer->count++] = p;
            n /= p;
        }
    }
    if (n > 1)
        answer->factors[answer->count++] = n;
}

static uint64_t splitmix64(uint64_t *state)
{
    uint64_t z = (*state += UINT64_C(0x9e3779b97f4a7c15));
    z = (z ^ (z >> 30)) * UINT64_C(0xbf58476d1ce4e5b9);
    z = (z ^ (z >> 27)) * UINT64_C(0x94d049bb133111eb);
    return z ^ (z >> 31);
}

static uint32_t uniform_below(uint64_t *state, uint32_t bound)
{
    uint64_t cut = (UINT64_C(0) - (uint64_t)bound) % bound;
    uint64_t draw;
    do {
        draw = splitmix64(state);
    } while (draw < cut);
    return (uint32_t)(draw % bound);
}

static uint32_t panel_input(Panel panel, uint64_t *state)
{
    if (panel == BALANCED) {
        uint32_t width = (uint32_t)(prime_count - first_12bit_prime);
        uint32_t i = uniform_below(state, width);
        uint32_t j = uniform_below(state, width - 1);
        if (j >= i)
            ++j;
        return small_primes[first_12bit_prime + i] *
               small_primes[first_12bit_prime + j];
    }
    for (;;) {
        uint32_t n = 1 + uniform_below(state, F24_LIMIT - 1);
        if (panel == UNIFORM)
            return n;
        Factorization factors;
        reference_factor(n, &factors);
        if (factors.count == 1)
            return n;
    }
}

#ifdef HAVE_FLINT
static void flint_factor(uint32_t n, Factorization *answer)
{
    n_factor_t f;
    n_factor(&f, n, 1);
    unsigned used = 0;
    /* FLINT returns (prime, exponent) pairs, in unspecified order. */
    for (int j = 0; j < f.num; ++j) {
        uint32_t p = (uint32_t)f.p[j];
        for (int k = 0; k < f.exp[j]; ++k) {
            unsigned i = used++;
            while (i && answer->factors[i - 1] > p) {
                answer->factors[i] = answer->factors[i - 1];
                --i;
            }
            answer->factors[i] = p;
        }
    }
    answer->count = used;
}
#endif

static void factor_panel(int method, const uint32_t *inputs, size_t count,
                         Factorization *answers)
{
#ifdef HAVE_FLINT
    if (method == F24_COUNT) {
        for (size_t i = 0; i < count; ++i)
            flint_factor(inputs[i], &answers[i]);
        return;
    }
#endif
    for (size_t i = 0; i < count; ++i)
        f24_run(method, inputs[i], answers[i].factors, &answers[i].count);
}

static uint64_t now_ns(clockid_t clock)
{
    struct timespec t;
    if (clock_gettime(clock, &t) != 0) {
        perror("clock_gettime");
        exit(EXIT_FAILURE);
    }
    return (uint64_t)t.tv_sec * UINT64_C(1000000000) + (uint64_t)t.tv_nsec;
}

/* Boundaries between factorizations are included in the checksum. */
static uint64_t checksum(const Factorization *answers, size_t count)
{
    uint64_t hash = UINT64_C(14695981039346656037);
    for (size_t i = 0; i < count; ++i) {
        const Factorization *a = &answers[i];
        if (a->count > MAX_FACTORS) {
            fprintf(stderr, "invalid factor count at index %zu\n", i);
            exit(EXIT_FAILURE);
        }
        hash = (hash ^ a->count) * UINT64_C(1099511628211);
        for (unsigned j = 0; j < a->count; ++j)
            hash = (hash ^ a->factors[j]) * UINT64_C(1099511628211);
    }
    return hash;
}

static int compare_elapsed(const void *a, const void *b)
{
    uint64_t x = *(const uint64_t *)a, y = *(const uint64_t *)b;
    return (x > y) - (x < y);
}

static void benchmark_panel(Panel panel, uint64_t seed, size_t count,
                            uint32_t *inputs, Factorization *expected,
                            Factorization *answers)
{
    uint64_t state = seed ^ (UINT64_C(0xd1b54a32d192ed03) * (1 + panel));
    for (size_t i = 0; i < count; ++i) {
        inputs[i] = panel_input(panel, &state);
        reference_factor(inputs[i], &expected[i]);
    }
    uint64_t expected_hash = checksum(expected, count);
    /* One complete untimed pass per method warms the code and verifies all
       multiplicities, independently of checksums. */
    for (int method = 0; method < METHOD_COUNT; ++method) {
        factor_panel(method, inputs, count, answers);
        for (size_t i = 0; i < count; ++i) {
            unsigned len = expected[i].count;
            if (answers[i].count != len ||
                memcmp(answers[i].factors, expected[i].factors,
                       len * sizeof(uint32_t)) != 0) {
                fprintf(stderr, "%s: incorrect factorization for %" PRIu32
                        " in %s\n", method_name(method), inputs[i], panels[panel]);
                exit(EXIT_FAILURE);
            }
        }
    }

    uint64_t elapsed[METHOD_COUNT][ROUNDS], cpu[METHOD_COUNT][ROUNDS];
    for (int round = 0; round < ROUNDS; ++round) {
        /* Rotation keeps the number of appearances in each slot within one. */
        for (int slot = 0; slot < METHOD_COUNT; ++slot) {
            int method = (round + slot + (int)panel) % METHOD_COUNT;
            uint64_t start = now_ns(CLOCK_MONOTONIC);
            uint64_t cpu_start = now_ns(CLOCK_THREAD_CPUTIME_ID);
            factor_panel(method, inputs, count, answers);
            cpu[method][round] = now_ns(CLOCK_THREAD_CPUTIME_ID) - cpu_start;
            elapsed[method][round] = now_ns(CLOCK_MONOTONIC) - start;
            if (checksum(answers, count) != expected_hash) {
                fprintf(stderr, "%s: timed checksum mismatch in %s\n",
                        method_name(method), panels[panel]);
                exit(EXIT_FAILURE);
            }
        }
    }
    for (int method = 0; method < METHOD_COUNT; ++method) {
        uint64_t sorted[ROUNDS];
        memcpy(sorted, elapsed[method], sizeof(sorted));
        qsort(sorted, ROUNDS, sizeof(sorted[0]), compare_elapsed);
        double median = (double)sorted[ROUNDS / 2] / (double)count;
        printf("result\t%s\t%s\t%zu\t%.3f\t%016" PRIx64 "\t",
               panels[panel], method_name(method), count, median, expected_hash);
        for (int i = 0; i < ROUNDS; ++i)
            printf("%s%" PRIu64, i ? "," : "", elapsed[method][i]);
        qsort(cpu[method], ROUNDS, sizeof(cpu[method][0]), compare_elapsed);
        printf("\t%.3f\n", (double)cpu[method][ROUNDS / 2] / (double)count);
    }
}

static int parse_uint64(const char *arg, uint64_t *out)
{
    char *end;
    if (*arg < '0' || *arg > '9')
        return 0;
    errno = 0;
    uintmax_t n = strtoumax(arg, &end, 0);
    if (errno || *end || n > UINT64_MAX)
        return 0;
    *out = (uint64_t)n;
    return 1;
}

int main(int argc, char **argv)
{
    size_t count = 32768;
    uint64_t seed = UINT64_C(0xdab4f24020261129);
    for (int i = 1; i < argc; i += 2) {
        uint64_t value;
        if (i + 1 >= argc || !parse_uint64(argv[i + 1], &value))
            goto bad_args;
        if (strcmp(argv[i], "--seed") == 0)
            seed = value;
        else if (strcmp(argv[i], "--count") == 0 &&
                 value > 0 && value <= SIZE_MAX / sizeof(Factorization))
            count = (size_t)value;
        else
            goto bad_args;
    }
    init_reference();
    uint32_t *inputs = malloc(count * sizeof(*inputs));
    Factorization *expected = malloc(count * sizeof(*expected));
    Factorization *answers = malloc(count * sizeof(*answers));
    if (!inputs || !expected || !answers) {
        fprintf(stderr, "cannot allocate panel of %zu integers\n", count);
        return EXIT_FAILURE;
    }
    printf("# seed=0x%016" PRIx64 " count=%zu rounds=%d clock=monotonic\n",
           seed, count, ROUNDS);
    puts("# setup: method, elapsed_ns, method_table_bytes, peak_construction_bytes");
    for (int method = 0; method < F24_COUNT; ++method) {
        uint64_t start = now_ns(CLOCK_MONOTONIC);
        f24_init(method);
        uint64_t elapsed = now_ns(CLOCK_MONOTONIC) - start;
        printf("setup\t%s\t%" PRIu64 "\t%zu\t%zu\n", method_name(method), elapsed,
               f24_bytes(method), f24_peak_bytes(method));
    }
#ifdef HAVE_FLINT
    printf("# FLINT %s; internal table size and initialization not measured\n",
           FLINT_VERSION);
#endif
    puts("# result: panel, method, inputs, median_ns/input, checksum, raw_round_ns, median_thread_cpu_ns/input");
    for (Panel panel = UNIFORM; panel < PANEL_COUNT; ++panel)
        benchmark_panel(panel, seed, count, inputs, expected, answers);
    free(answers);
    free(expected);
    free(inputs);
    return EXIT_SUCCESS;
bad_args:
    fprintf(stderr, "usage: %s [--count N] [--seed N]\n", argv[0]);
    return EXIT_FAILURE;
}
