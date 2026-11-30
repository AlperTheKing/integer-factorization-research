/* Single-input bridge to the public TIFA C API on the reference104 panel. */
#define _POSIX_C_SOURCE 200809L
#include <tifa_factor.h>
#include <flint/fmpz.h>
#include <flint/fmpz_factor.h>
#include <flint/ulong_extras.h>
#include <inttypes.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#ifdef __APPLE__
#include <mach/mach_time.h>
static mach_timebase_info_data_t timebase;
#endif

typedef __uint128_t wide;

static uint64_t nanos(clockid_t clock)
{
#ifdef __APPLE__
    if (clock == CLOCK_MONOTONIC)
        return (uint64_t)(((wide)mach_absolute_time() * timebase.numer) / timebase.denom);
#endif
    struct timespec t;
    if (clock_gettime(clock, &t)) abort();
    return (uint64_t)t.tv_sec * 1000000000 + (uint64_t)t.tv_nsec;
}

static int valid_pair(wide n, unsigned long p, unsigned long q)
{
    return p != q && (wide)p * q == n && n_is_prime(p) && n_is_prime(q);
}

/* Only n reaches the factoring API. The caller owns the certified labels. */
static int solve(const mpz_t n, wide words, unsigned long *p, unsigned long *q)
{
    mpz_array_t *factors = alloc_mpz_array(8);
    uint32_array_t *mult = alloc_uint32_array(8);
    const tifa_options_t options = {.threads = 1, .hint = TIFA_FACTOR_RANDOM};
    ecode_t status = tifa_factor(factors, mult, n, FIND_COMPLETE_FACTORIZATION, &options);
    int ok = status == COMPLETE_FACTORIZATION_FOUND && factors->length == 2
        && mult->length == 2 && mult->data[0] == 1 && mult->data[1] == 1
        && mpz_fits_ulong_p(factors->data[0]) && mpz_fits_ulong_p(factors->data[1]);
    if (ok) {
        *p = mpz_get_ui(factors->data[0]);
        *q = mpz_get_ui(factors->data[1]);
        ok = valid_pair(words, *p, *q);
    }
    free_mpz_array(factors);
    free_uint32_array(mult);
    if (!ok) {
        fmpz_t input;
        fmpz_factor_t result;
        fmpz_init(input);
        fmpz_set_mpz(input, n);
        fmpz_factor_init(result);
        fmpz_factor(result, input);
        if (result->num != 2 || result->exp[0] != 1 || result->exp[1] != 1
            || !fmpz_abs_fits_ui(result->p) || !fmpz_abs_fits_ui(result->p + 1)) abort();
        *p = fmpz_get_ui(result->p);
        *q = fmpz_get_ui(result->p + 1);
        if (!valid_pair(words, *p, *q)) abort();
        fmpz_factor_clear(result);
        fmpz_clear(input);
    }
    if (*p > *q) {
        unsigned long tmp = *p;
        *p = *q;
        *q = tmp;
    }
    return !ok;
}

int main(void)
{
    _Static_assert(ULONG_MAX == UINT64_MAX && GMP_NUMB_BITS == 64, "requires 64-bit words");
#ifdef __APPLE__
    if (mach_timebase_info(&timebase) != KERN_SUCCESS || !timebase.denom) abort();
#endif
    flint_set_num_threads(1);
    char line[192], hex[28];
    mpz_t n;
    mpz_init(n);
    unsigned seed, id, bits, count = 0;
    unsigned long expected_p, expected_q, p, q;
    if (!fgets(line, sizeof(line), stdin)) return 2;
    puts("seed\tid\tbits\tn_hex\tmethod\tp_hex\tq_hex\tfallback\twall_ns\tcpu_ns");
    while (fgets(line, sizeof(line), stdin)) {
        if (sscanf(line, "%u %u %u %27s %lx %lx", &seed,&id,&bits,hex,&expected_p,&expected_q) != 6
            || mpz_set_str(n, hex, 16) || mpz_sizeinbase(n, 2) != bits
            || bits < 72 || bits > 104 || expected_p >= expected_q) abort();
        wide words = ((wide)mpz_getlimbn(n, 1) << 64) | mpz_getlimbn(n, 0);
        if (!valid_pair(words, expected_p, expected_q)) abort();
        uint64_t cpu = nanos(CLOCK_THREAD_CPUTIME_ID);
        uint64_t wall = nanos(CLOCK_MONOTONIC);
        int fallback = solve(n, words, &p, &q);
        wall = nanos(CLOCK_MONOTONIC) - wall;
        cpu = nanos(CLOCK_THREAD_CPUTIME_ID) - cpu;
        if (p != expected_p || q != expected_q) abort();
        printf("%u\t%u\t%u\t%s\ttifa\t%lx\t%lx\t%d\t%" PRIu64 "\t%" PRIu64 "\n",
               seed, id, bits, hex, p, q, fallback, wall, cpu);
        count++;
    }
    mpz_clear(n);
    return !count || ferror(stdin) || fflush(stdout);
}
