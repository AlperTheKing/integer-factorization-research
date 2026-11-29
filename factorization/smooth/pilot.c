#define _POSIX_C_SOURCE 200809L

#include <errno.h>
#include <inttypes.h>
#include <limits.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#include <gmp.h>
#include <flint/fmpz.h>
#include <flint/fmpz_factor.h>

enum { BOUND = 997, PRIME_COUNT = 168, SPARSE_COUNT = 8 };
enum Method { BLOCK, STRAIGHT, TRIAL_RANGE, TRIAL_TREE, GENERAL, VALUATION_BLOCK, METHOD_COUNT };
enum { ROUNDS = METHOD_COUNT };
#ifndef SMOOTH_STAGE
static const char *const methods[] = {
    "GMP-word-block", "GMP-trial", "FLINT-trial-range", "FLINT-trial", "FLINT-general",
    "GMP-valuation-block"
};
#endif

/* Position i is the exponent of primes[i]; zero means absent. */
typedef struct { uint16_t exp[PRIME_COUNT]; } Factors;
typedef struct { mpz_t n; fmpz_t fn; Factors expected; } Input;
typedef struct { int start, end; unsigned long product; } Block;
typedef struct { mpz_t work; fmpz_factor_t fac; } Workspace;

static unsigned long primes[PRIME_COUNT], inverse[PRIME_COUNT], max_quot[PRIME_COUNT];
static int prime_index[BOUND + 1];
static mpz_t prime_z[PRIME_COUNT];
static Block blocks[PRIME_COUNT], valuation_blocks[PRIME_COUNT];
static int nblocks, nvaluation_blocks;

static void fail(const char *why)
{
    fprintf(stderr, "%s\n", why);
    exit(EXIT_FAILURE);
}

static uint64_t now(clockid_t id)
{
    struct timespec t;
    if (clock_gettime(id, &t))
        fail("clock_gettime failed");
    return (uint64_t)t.tv_sec * UINT64_C(1000000000) + (uint64_t)t.tv_nsec;
}

/* Skip 2; each remaining product fits exactly in one word. */
static int make_blocks(Block *result, const unsigned long *powers)
{
    int i = 1, count = 0;
    while (i < PRIME_COUNT) {
        Block *b = &result[count++];
        b->start = i;
        b->product = 1;
        do {
            b->product *= powers[i++];
        } while (i < PRIME_COUNT && b->product <= ULONG_MAX / powers[i]);
        b->end = i;
    }
    return count;
}

static void setup(void)
{
    unsigned char composite[BOUND + 1] = {0};
    unsigned long cubes[PRIME_COUNT];
    int count = 0;
    for (int i = 0; i <= BOUND; ++i)
        prime_index[i] = -1;
    for (int n = 2; n <= BOUND; ++n) {
        if (composite[n])
            continue;
        if (count >= PRIME_COUNT)
            fail("prime table overflow");
        unsigned long p = (unsigned)n;
        primes[count] = p;
        cubes[count] = p * p * p;
        prime_index[n] = count;
        mpz_init_set_ui(prime_z[count], p);
        if (n != 2) {
            unsigned long x = 1;
            for (size_t bits = 1; bits < CHAR_BIT * sizeof(x); bits *= 2)
                x *= 2 - p * x;
            inverse[count] = x;
            max_quot[count] = ULONG_MAX / p;
        }
        ++count;
        for (int j = n * n; j <= BOUND; j += n)
            composite[j] = 1;
    }
    if (count != PRIME_COUNT)
        fail("unexpected number of primes");
    nblocks = make_blocks(blocks, primes);
    nvaluation_blocks = make_blocks(valuation_blocks, cubes);
}

static uint64_t random64(uint64_t *state)
{
    uint64_t z = (*state += UINT64_C(0x9e3779b97f4a7c15));
    z = (z ^ (z >> 30)) * UINT64_C(0xbf58476d1ce4e5b9);
    z = (z ^ (z >> 27)) * UINT64_C(0x94d049bb133111eb);
    return z ^ (z >> 31);
}

static unsigned uniform(uint64_t *state, unsigned bound)
{
    uint64_t r, cutoff = (UINT64_C(0) - (uint64_t)bound) % bound;
    do { r = random64(state); } while (r < cutoff);
    return (unsigned)(r % bound);
}

/* Each attempt chooses primes with replacement until the requested number
   of bits is reached or exceeded, rejecting overshoots. A sparse input uses
   a uniformly sampled 8-prime alphabet fixed across its attempts. */
static void make_input(Input *x, unsigned bits, int sparse, uint64_t *state)
{
    unsigned alphabet[SPARSE_COUNT];
    if (sparse) {
        for (unsigned i = 0; i < SPARSE_COUNT; ++i) {
            unsigned j, p;
            do {
                p = uniform(state, PRIME_COUNT);
                for (j = 0; j < i && alphabet[j] != p; ++j) {}
            } while (j < i);
            alphabet[i] = p;
        }
    }
    size_t length;
    do {
        memset(&x->expected, 0, sizeof(x->expected));
        mpz_set_ui(x->n, 1);
        do {
            unsigned i = sparse ? alphabet[uniform(state, SPARSE_COUNT)] :
                                  uniform(state, PRIME_COUNT);
            mpz_mul_ui(x->n, x->n, primes[i]);
            ++x->expected.exp[i];
            length = mpz_sizeinbase(x->n, 2);
        } while (length < bits);
    } while (length != bits);
    fmpz_set_mpz(x->fn, x->n);
}

static void strip_valuation_block(mpz_t n, const Block *block, Factors *f)
{
    unsigned long rem = mpz_fdiv_ui(n, block->product);
    unsigned long divisor = 1;
    for (int i = block->start; i < block->end; ++i) {
        unsigned long q1 = rem * inverse[i];
        if (q1 > max_quot[i])
            continue;
        unsigned long q2 = q1 * inverse[i];
        if (q2 > max_quot[i]) {
            f->exp[i] = 1;
            divisor *= primes[i];
        } else if (q2 * inverse[i] > max_quot[i]) {
            f->exp[i] = 2;
            divisor *= primes[i] * primes[i];
        } else {
            /* p^3 divides the residue, so determine the full exponent in n. */
            f->exp[i] = (uint16_t)mpz_remove(n, n, prime_z[i]);
        }
    }
    /* The product of all unsaturated prime powers divides the block modulus. */
    if (divisor > 1)
        mpz_divexact_ui(n, n, divisor);
}

static void factor_gmp(enum Method method, mpz_t n, const Input *x, Factors *f)
{
    mpz_set(n, x->n);
    mp_bitcnt_t twos = mpz_scan1(n, 0);
    if (twos) {
        f->exp[0] = (uint16_t)twos;
        mpz_tdiv_q_2exp(n, n, twos);
    }
    if (method == STRAIGHT) {
        for (int i = 1; i < PRIME_COUNT && mpz_cmp_ui(n, 1) > 0; ++i)
            if (mpz_divisible_ui_p(n, primes[i]))
                f->exp[i] = (uint16_t)mpz_remove(n, n, prime_z[i]);
    } else if (method == VALUATION_BLOCK) {
        for (int k = 0; k < nvaluation_blocks && mpz_cmp_ui(n, 1) > 0; ++k)
            strip_valuation_block(n, &valuation_blocks[k], f);
    } else {
        for (int k = 0; k < nblocks && mpz_cmp_ui(n, 1) > 0; ++k) {
            const Block *b = &blocks[k];
            unsigned long rem = mpz_fdiv_ui(n, b->product);
            for (int i = b->start; i < b->end; ++i) {
                /* Exact word divisibility by the inverse of the odd prime. */
                if (rem * inverse[i] <= max_quot[i])
                    f->exp[i] = (uint16_t)mpz_remove(n, n, prime_z[i]);
            }
        }
    }
}

#ifndef SMOOTH_STAGE
static void factor_flint(enum Method method, fmpz_factor_t fac, const Input *x, Factors *f)
{
    int complete = 1;
    if (method == TRIAL_RANGE)
        complete = fmpz_factor_trial_range(fac, x->fn, 0, PRIME_COUNT);
    else if (method == TRIAL_TREE)
        complete = fmpz_factor_trial(fac, x->fn, PRIME_COUNT);
    else
        fmpz_factor(fac, x->fn);
    if (!complete || fac->sign != 1)
        fail("FLINT left an unfactored cofactor");
    for (slong j = 0; j < fac->num; ++j) {
        if (fmpz_cmp_ui(fac->p + j, BOUND) > 0)
            fail("FLINT reported a factor larger than the bound");
        unsigned long p = fmpz_get_ui(fac->p + j);
        int i = prime_index[p];
        if (i < 0 || !fac->exp[j] || fac->exp[j] > UINT16_MAX || f->exp[i])
            fail("invalid FLINT factor or exponent");
        f->exp[i] = (uint16_t)fac->exp[j];
    }
}

static void run(enum Method method, Workspace *work, const Input *in, Factors *out, size_t count)
{
    for (size_t j = 0; j < count; ++j) {
        memset(&out[j], 0, sizeof(out[j]));
        if (method == BLOCK || method == STRAIGHT || method == VALUATION_BLOCK) {
            factor_gmp(method, work->work, &in[j], &out[j]);
            if (mpz_cmp_ui(work->work, 1))
                fail("GMP left an unfactored cofactor");
        } else
            factor_flint(method, work->fac, &in[j], &out[j]);
    }
}

static void verify(enum Method method, const Input *in, const Factors *out, size_t count)
{
    for (size_t j = 0; j < count; ++j) {
        if (memcmp(&in[j].expected, &out[j], sizeof(out[j])) != 0) {
            fprintf(stderr, "incorrect factorization from %s at index %zu\n", methods[method], j);
            exit(EXIT_FAILURE);
        }
    }
}

static int compare_u64(const void *a, const void *b)
{
    uint64_t x = *(const uint64_t *)a, y = *(const uint64_t *)b;
    return (x > y) - (x < y);
}

static double median(const uint64_t times[ROUNDS], size_t count)
{
    uint64_t sorted[ROUNDS];
    memcpy(sorted, times, sizeof(sorted));
    qsort(sorted, ROUNDS, sizeof(sorted[0]), compare_u64);
    double left = (double)sorted[(ROUNDS - 1) / 2];
    double right = (double)sorted[ROUNDS / 2];
    return (left + right) / (2.0 * (double)count);
}

static void raw_times(const uint64_t times[ROUNDS])
{
    for (int i = 0; i < ROUNDS; ++i)
        printf("%s%" PRIu64, i ? "," : "", times[i]);
}

static void panel(unsigned bits, int sparse, uint64_t seed, size_t count,
                  Input *in, Factors *out, Workspace *work)
{
    uint64_t state = seed ^ ((uint64_t)bits << 32) ^ (uint64_t)sparse;
    uint64_t digest = UINT64_C(14695981039346656037);
    for (size_t j = 0; j < count; ++j) {
        make_input(&in[j], bits, sparse, &state);
        for (int k = 0; k < PRIME_COUNT; ++k)
            digest = (digest ^ in[j].expected.exp[k]) * UINT64_C(1099511628211);
    }
    for (int method = 0; method < METHOD_COUNT; ++method) {
        run(method, work, in, out, count);
        verify(method, in, out, count);
    }
    uint64_t wall[METHOD_COUNT][ROUNDS], cpu[METHOD_COUNT][ROUNDS];
    for (int round = 0; round < ROUNDS; ++round) {
        for (int slot = 0; slot < METHOD_COUNT; ++slot) {
            int method = (round + slot) % METHOD_COUNT;
            uint64_t start = now(CLOCK_MONOTONIC);
            uint64_t thread = now(CLOCK_THREAD_CPUTIME_ID);
            run(method, work, in, out, count);
            cpu[method][round] = now(CLOCK_THREAD_CPUTIME_ID) - thread;
            wall[method][round] = now(CLOCK_MONOTONIC) - start;
            verify(method, in, out, count);
        }
    }
    for (int method = 0; method < METHOD_COUNT; ++method) {
        printf("result\t%" PRIu64 "\t%u\t%s\t%s\t%zu\t%.2f\t%.2f\t%016" PRIx64 "\t",
               seed, bits, sparse ? "8-prime-alphabet" : "168-prime-alphabet",
               methods[method], count, median(wall[method], count),
               median(cpu[method], count), digest);
        raw_times(wall[method]);
        putchar('\t');
        raw_times(cpu[method]);
        putchar('\n');
    }
}

static uint64_t parse(const char *s)
{
    if (*s < '0' || *s > '9')
        fail("invalid unsigned integer option");
    char *end;
    errno = 0;
    uintmax_t x = strtoumax(s, &end, 0);
    if (errno || *end || x > UINT64_MAX)
        fail("invalid unsigned integer option");
    return (uint64_t)x;
}

int main(int argc, char **argv)
{
    uint64_t seeds[2] = {997059, 997067};
    int nseeds = 0;
    size_t count = 64;
    for (int i = 1; i < argc; i += 2) {
        if (i + 1 >= argc)
            fail("usage: pilot [--seed N [--seed M]] [--count Q]");
        uint64_t value = parse(argv[i + 1]);
        if (strcmp(argv[i], "--seed") == 0 && nseeds < 2)
            seeds[nseeds++] = value;
        else if (strcmp(argv[i], "--count") == 0 && value > 0 &&
                 value <= SIZE_MAX / sizeof(Input) && value <= SIZE_MAX / sizeof(Factors))
            count = (size_t)value;
        else
            fail("invalid option");
    }
    if (!nseeds)
        nseeds = 2;
    uint64_t start = now(CLOCK_MONOTONIC);
    setup();
    printf("# FLINT=%s GMP=%s B=%d primes=%d blocks=%d cube_blocks=%d rounds=%d word_bits=%zu setup_ns=%" PRIu64 "\n",
           FLINT_VERSION, gmp_version, BOUND, PRIME_COUNT, nblocks, nvaluation_blocks, ROUNDS,
           sizeof(unsigned long) * CHAR_BIT, now(CLOCK_MONOTONIC) - start);
    puts("# result: seed bits panel method inputs median_wall_ns/input median_thread_ns/input checksum raw_wall_ns raw_thread_ns");
    Input *in = calloc(count, sizeof(*in));
    Factors *out = calloc(count, sizeof(*out));
    if (!in || !out)
        fail("cannot allocate inputs and outputs");
    for (size_t i = 0; i < count; ++i) {
        mpz_init2(in[i].n, 2064);
        fmpz_init(in[i].fn);
    }
    Workspace work;
    mpz_init2(work.work, 2064);
    fmpz_factor_init(work.fac);
    const unsigned sizes[] = {256, 1024, 2048};
    for (int s = 0; s < nseeds; ++s)
        for (size_t b = 0; b < sizeof(sizes) / sizeof(sizes[0]); ++b)
            for (int sparse = 0; sparse <= 1; ++sparse)
                panel(sizes[b], sparse, seeds[s], count, in, out, &work);
    fmpz_factor_clear(work.fac);
    mpz_clear(work.work);
    for (size_t i = 0; i < count; ++i) {
        mpz_clear(in[i].n);
        fmpz_clear(in[i].fn);
    }
    free(in);
    free(out);
    for (int i = 0; i < PRIME_COUNT; ++i)
        mpz_clear(prime_z[i]);
    return EXIT_SUCCESS;
}
#endif
