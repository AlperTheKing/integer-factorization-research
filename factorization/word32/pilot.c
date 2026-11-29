/* Exact factoring on generated, positive uint32_t inputs. Compare identical
   prime/exponent outputs; FLINT's ordering is immaterial. No external inputs. */
#include <flint/flint.h>
#include <flint/ulong_extras.h>
#include <errno.h>
#include <inttypes.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

enum { PRIME_COUNT = 6542, SMALL_LIMIT = 65536, BALANCED_FLOOR = 32768 };
static uint16_t primes[PRIME_COUNT];
static uint32_t inverses[PRIME_COUNT], quotient_limits[PRIME_COUNT];
static uint8_t small_factor[SMALL_LIMIT / 2], square_mod_256[256];
static uint8_t fermat_steps[128][256]; /* Strictly next admissible a. */
static size_t balanced_start;

static void initialize(void)
{
    size_t count = 0;
    for (unsigned p = 3; p * p < SMALL_LIMIT; p += 2) {
        if (small_factor[p / 2])
            continue;
        for (unsigned j = p * p; j < SMALL_LIMIT; j += 2 * p) {
            if (!small_factor[j / 2])
                small_factor[j / 2] = (uint8_t)p;
        }
    }
    primes[count++] = 2;
    for (uint32_t p = 3; p < SMALL_LIMIT; p += 2) {
        if (small_factor[p / 2] != 0)
            continue;
        uint32_t inv = p;
        for (int j = 0; j < 5; j++)
            inv *= 2u - p * inv;
        if (count >= PRIME_COUNT)
            abort();
        primes[count] = (uint16_t)p;
        inverses[count] = inv;
        quotient_limits[count] = UINT32_MAX / p;
        if (p < BALANCED_FLOOR)
            balanced_start = count + 1;
        count++;
    }
    if (count != PRIME_COUNT)
        abort();
    for (unsigned i = 0; i < 256; i++)
        square_mod_256[(i * i) & 255u] = 1;
    for (unsigned n = 1; n < 256; n += 2) {
        unsigned next = 512;
        for (int a = 511; a >= 0; a--) {
            if (a < 256)
                fermat_steps[n / 2][a] = (uint8_t)(next - (unsigned)a);
            if (square_mod_256[((unsigned)(a * a) - n) & 255u])
                next = (unsigned)a;
        }
    }
}

static void append(n_factor_t *out, uint32_t p, unsigned exp)
{
    out->p[out->num] = p;
    out->exp[out->num++] = exp;
}

static void trial(n_factor_t *out, uint32_t n)
{
    out->num = 0;
    for (size_t i = 0; i < PRIME_COUNT; i++) {
        uint32_t p = primes[i];
        if (p * p > n)
            break;
        if (n % p == 0) {
            unsigned exp = 0;
            do {
                n /= p;
                exp++;
            } while (n % p == 0);
            append(out, p, exp);
        }
    }
    if (n > 1)
        append(out, n, 1);
}

static uint32_t strip_twos(n_factor_t *out, uint32_t n)
{
    if ((n & 1u) == 0) {
        unsigned e = (unsigned)__builtin_ctz(n);
        append(out, 2, e);
        n >>= e;
    }
    return n;
}

/* For odd p and its inverse modulo 2^32, n*inv <= floor((2^32-1)/p)
   holds exactly when p divides n; that product is then the exact quotient. */
static uint32_t remove_prime(n_factor_t *out, uint32_t n, size_t i)
{
    uint32_t q = n * inverses[i];
    if (q > quotient_limits[i])
        return n;
    unsigned e = 0;
    do {
        n = q;
        q = n * inverses[i];
        e++;
    } while (q <= quotient_limits[i]);
    append(out, primes[i], e);
    return n;
}

static void inverse_trial(n_factor_t *out, uint32_t n)
{
    out->num = 0;
    n = strip_twos(out, n);
    for (size_t i = 1; i < PRIME_COUNT; i++) {
        uint32_t p = primes[i];
        if (p * p > n)
            break;
        n = remove_prime(out, n, i);
    }
    if (n > 1)
        append(out, n, 1);
}

static void finish_small(n_factor_t *out, uint32_t n)
{
    while (n > 1) {
        uint32_t p = small_factor[n / 2]; /* caller has removed 2 */
        if (!p) {
            append(out, n, 1);
            return;
        }
        unsigned e = 0;
        do {
            n /= p;
            e++;
        } while (n % p == 0);
        append(out, p, e);
    }
}

static uint32_t gcd32(uint32_t a, uint32_t b)
{
    while (b) {
        uint32_t r = a % b;
        a = b;
        b = r;
    }
    return a;
}

/* Bounded one-line square search after a residual is proven semiprime.
   For all products below, the integer argument to sqrt is < 2^53.
   Every accepted square and factor is checked as an integer. */
static uint32_t square_split(uint32_t n)
{
    uint32_t root = (uint32_t)sqrt((double)n);
    if ((uint64_t)root * root == n)
        return root;
    for (unsigned step = 0; step < 64; step++) {
        uint32_t k = step == 0 ? 1 : 480u * step;
        uint64_t kn = (uint64_t)k * n;
        uint32_t a = (uint32_t)sqrt((double)kn);
        if ((uint64_t)a * a < kn)
            a++;
        uint64_t gap = (uint64_t)a * a - kn;
        if (!square_mod_256[gap & 255u])
            continue;
        uint32_t b = (uint32_t)sqrt((double)gap);
        if ((uint64_t)b * b == gap) {
            uint32_t p = gcd32(a - b, n);
            if (p > 1 && p < n)
                return p;
        }
    }
    return 0;
}

/* Ordinary Fermat search in its first 4096 integer positions. For odd n,
   ((n+1)/2)^2 - n is a square. Admissible a therefore exist modulo 256,
   and have period 128 or less, so one byte holds each strictly positive step. */
static uint32_t fermat_wheel_split(uint32_t n)
{
    const uint8_t *steps = fermat_steps[(n & 255u) / 2];
    uint32_t a = (uint32_t)sqrt((double)n);
    if ((uint64_t)a * a < n)
        a++;
    const uint32_t end = a + 4096u;
    a += (uint32_t)steps[(a - 1u) & 255u] - 1u;
    while (a < end) {
        uint64_t gap = (uint64_t)a * a - n;
        uint32_t b = (uint32_t)sqrt((double)gap);
        if ((uint64_t)b * b == gap && a - b > 1u)
            return a - b;
        a += steps[a & 255u];
    }
    return 0;
}

typedef uint32_t (*split_fn)(uint32_t);

static void candidate_rest(n_factor_t *out, uint32_t n, size_t i, split_fn split)
{
    if (n < SMALL_LIMIT) {
        finish_small(out, n);
        return;
    }
    /* FLINT's exact word primality routine is shared infrastructure. */
    if (n_is_prime(n)) {
        append(out, n, 1);
        return;
    }
    for (; i < PRIME_COUNT; i++) {
        uint32_t p = primes[i];
        if ((uint64_t)p * p * p > n)
            break;
        uint32_t reduced = remove_prime(out, n, i);
        if (reduced != n) {
            candidate_rest(out, reduced, i + 1, split);
            return;
        }
    }
    /* Every remaining prime divisor >= p with p^3 > n. Since n was proved
       composite, any proper divisor and complementary cofactor are prime. */
    uint32_t f = split(n);
    if (!f) {
        for (; i < PRIME_COUNT; i++) {
            uint32_t p = primes[i];
            if (p * p > n)
                break;
            if (n * inverses[i] <= quotient_limits[i]) {
                f = p;
                break;
            }
        }
    }
    if (!f)
        abort();
    uint32_t q = n / f;
    if (q == f) {
        append(out, f, 2);
    } else {
        append(out, f < q ? f : q, 1);
        append(out, f < q ? q : f, 1);
    }
}

static void factor_with_split(n_factor_t *out, uint32_t n, split_fn split)
{
    out->num = 0;
    n = strip_twos(out, n);
    for (size_t i = 1; primes[i] <= 43 && n >= SMALL_LIMIT; i++)
        n = remove_prime(out, n, i);
    /* If n is still large, all primes through 43 have been removed. */
    candidate_rest(out, n, 14, split); /* prime[14] = 47 */
}

static void candidate(n_factor_t *out, uint32_t n)
{
    factor_with_split(out, n, square_split);
}

static void fermat_mod256(n_factor_t *out, uint32_t n)
{
    factor_with_split(out, n, fermat_wheel_split);
}

static void flint_baseline(n_factor_t *out, uint32_t n)
{
    n_factor(out, n, 1);
}

#ifdef WORD32_BLOCKED
#include "blocked.h"
#endif

static uint64_t random64(uint64_t *state)
{
    uint64_t s = (*state += UINT64_C(0x9e3779b97f4a7c15));
    s = (s ^ (s >> 30)) * UINT64_C(0xbf58476d1ce4e5b9);
    s = (s ^ (s >> 27)) * UINT64_C(0x94d049bb133111eb);
    return s ^ (s >> 31);
}

static uint32_t draw_uniform(uint64_t *state)
{
    uint32_t n;
    do { n = (uint32_t)random64(state); } while (!n);
    return n;
}

static uint32_t draw_balanced(uint64_t *state)
{
    size_t choices = PRIME_COUNT - balanced_start;
    uint32_t n;
    do {
        uint32_t p = primes[balanced_start + random64(state) % choices];
        uint32_t q = primes[balanced_start + random64(state) % choices];
        n = p * q;
    } while (n < (UINT32_C(1) << 31));
    return n;
}

typedef void (*factor_fn)(n_factor_t *, uint32_t);
static const struct { const char *name; factor_fn factor; } methods[] = {
    {"trial", trial}, {"inverse_trial", inverse_trial},
    {"flint", flint_baseline}, {"candidate", candidate},
    {"fermat_mod256", fermat_mod256},
#ifdef WORD32_BLOCKED
    {"front_scalar_trial", front_scalar_trial},
    {"front_block8_trial", front_block8_trial},
    {"front_block8_fermat", front_block8_fermat},
#endif
};
enum { METHOD_COUNT = sizeof(methods) / sizeof(methods[0]) };

static int same_factors(const n_factor_t *a, const n_factor_t *b)
{
    if (a->num != b->num)
        return 0;
    for (int i = 0; i < a->num; i++) {
        int found = 0;
        for (int j = 0; j < b->num; j++)
            if (a->p[i] == b->p[j] && a->exp[i] == b->exp[j])
                found = 1;
        if (!found)
            return 0;
    }
    return 1;
}

static void verify(uint32_t n)
{
    n_factor_t expected, got;
    trial(&expected, n);
    for (size_t j = 1; j < METHOD_COUNT; j++) {
        methods[j].factor(&got, n);
        if (!same_factors(&expected, &got)) {
            fprintf(stderr, "Mismatch for %" PRIu32 " in %s\n", n, methods[j].name);
            exit(1);
        }
    }
}

static double seconds(void)
{
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC, &ts) != 0)
        abort();
    return ts.tv_sec + 1e-9 * ts.tv_nsec;
}

#ifdef WORD32_BLOCKED
static double thread_seconds(void)
{
    struct timespec ts;
    if (clock_gettime(CLOCK_THREAD_CPUTIME_ID, &ts) != 0)
        abort();
    return ts.tv_sec + 1e-9 * ts.tv_nsec;
}
#endif

static uint64_t run(factor_fn factor, const uint32_t *inputs, size_t size)
{
    uint64_t sum = 0;
    for (size_t i = 0; i < size; i++) {
        n_factor_t fac;
        factor(&fac, inputs[i]);
        for (int j = 0; j < fac.num; j++)
            sum += (uint64_t)fac.p[j] * (1u + fac.exp[j]);
    }
    return sum;
}

static void panel(const char *name, uint32_t (*draw)(uint64_t *),
                  size_t size, unsigned repeats, uint64_t seed)
{
    uint32_t *inputs = malloc(size * sizeof(*inputs));
    if (!inputs)
        abort();
    for (size_t i = 0; i < size; i++)
        inputs[i] = draw(&seed);
    for (size_t i = 0; i < size && i < 256; i++)
        verify(inputs[i]);
#ifdef WORD32_BLOCKED
    /* Each method gets the same 256 off-panel inputs just before timing. */
    uint32_t warm_inputs[256];
    uint64_t warm_seed = seed ^ UINT64_C(0xc53a490d247da10b);
    for (size_t i = 0; i < 256; ++i)
        warm_inputs[i] = draw(&warm_seed);
    const uint64_t warm_reference = run(trial, warm_inputs, 256);
#endif
    uint64_t reference = 0;
    for (unsigned r = 0; r < repeats; r++) {
        for (unsigned j = 0; j < METHOD_COUNT; j++) {
            unsigned id = (r + j) % METHOD_COUNT;
#ifdef WORD32_BLOCKED
            if (run(methods[id].factor, warm_inputs, 256) != warm_reference)
                abort();
            double cpu_begin = thread_seconds();
#endif
            double begin = seconds();
            uint64_t checksum = run(methods[id].factor, inputs, size);
            double elapsed = seconds() - begin;
#ifdef WORD32_BLOCKED
            double cpu = thread_seconds() - cpu_begin;
#endif
            if (r == 0 && j == 0)
                reference = checksum;
            if (checksum != reference)
                abort();
            printf("%s,%u,%s,%zu,%.3f,%" PRIu64,
                   name, r + 1, methods[id].name, size, elapsed * 1e9 / size, checksum);
#ifdef WORD32_BLOCKED
            printf(",%.3f", cpu * 1e9 / size);
#endif
            putchar('\n');
        }
    }
    free(inputs);
}

static uint64_t parse_u64(const char *s)
{
    char *end;
    errno = 0;
    uint64_t v = strtoull(s, &end, 0);
    if (!s[0] || s[0] == '-' || *end || errno) {
        fprintf(stderr, "Invalid integer: %s\n", s);
        exit(2);
    }
    return v;
}

int main(int argc, char **argv)
{
    double setup_start = seconds();
    initialize();
    flint_set_num_threads(1);
    double setup = seconds() - setup_start;
    if (argc == 2 && strcmp(argv[1], "sanity") == 0) {
        uint32_t low = primes[balanced_start], high = primes[PRIME_COUNT - 1];
        if (fermat_wheel_split(low * high) != low ||
            fermat_wheel_split(high * high) != high)
            abort();
        static const uint32_t edge[] = {
            65537u, 65537u * 43u, UINT32_MAX, UINT32_MAX - 4,
            65521u * 65521u, 46337u * 46349u, 1621u * 1621u * 1621u,
            UINT32_C(1) << 31, 3u * 5u * 7u * 11u * 13u * 17u * 19u * 23u,
#ifdef WORD32_BLOCKED
            3215031751u, 149u * 149u * 151u, 151u * 151u * 151u,
            7u * 7u * 11u * 13u * 17u * 19u * 23u,
            1048573u, 1048577u, UINT32_C(4294967291)
#endif
        };
        for (uint32_t n = 1; n <= SMALL_LIMIT; n++)
            verify(n);
        for (size_t i = 0; i < sizeof(edge) / sizeof(edge[0]); i++)
            verify(edge[i]);
        uint64_t seed = UINT64_C(197403);
        for (unsigned j = 0; j < 1024; j++) {
            verify(draw_uniform(&seed));
            verify(draw_balanced(&seed));
        }
        printf("sanity ok; exhaustive 1..65536, %zu edges, 2048 generated cases\n",
               sizeof(edge) / sizeof(edge[0]));
        return 0;
    }
    if (argc == 4 && strcmp(argv[1], "verify") == 0) {
        uint64_t count = parse_u64(argv[2]), seed = parse_u64(argv[3]);
        if (!count || count > 10000000)
            return 2;
        uint64_t balanced_seed = seed ^ UINT64_C(0x712a5);
        for (uint64_t i = 0; i < count; i++) {
            verify(draw_uniform(&seed));
            verify(draw_balanced(&balanced_seed));
        }
        printf("verified complete factors on %" PRIu64 " inputs per panel\n", count);
        return 0;
    }
    if (argc != 5 || strcmp(argv[1], "bench") != 0) {
        fprintf(stderr, "usage: %s sanity | verify count seed | bench count repeats seed\n", argv[0]);
        return 2;
    }
    uint64_t count = parse_u64(argv[2]), repeats = parse_u64(argv[3]);
    uint64_t seed = parse_u64(argv[4]);
    if (!count || count > 10000000 || !repeats || repeats > 100)
        return 2;
    printf("# FLINT %s; seed=%" PRIu64 "; setup_ms=%.3f; pilot_tables=%zu bytes\n",
           flint_version, seed, setup * 1000,
           sizeof(primes) + sizeof(inverses) + sizeof(quotient_limits)
           + sizeof(small_factor) + sizeof(square_mod_256) + sizeof(fermat_steps));
#ifdef WORD32_BLOCKED
    puts("panel,repeat,method,count,ns_per_input,checksum,thread_cpu_ns_per_input");
#else
    puts("panel,repeat,method,count,ns_per_input,checksum");
#endif
    panel("uniform32", draw_uniform, (size_t)count, (unsigned)repeats, seed);
    panel("balanced32", draw_balanced, (size_t)count, (unsigned)repeats, seed ^ UINT64_C(0x712a5));
    return 0;
}
