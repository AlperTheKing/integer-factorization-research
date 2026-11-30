/* Complete-output driver for TinySIQS128 on the 72–104-bit semiprime study. */
#define _POSIX_C_SOURCE 200809L
#include "tinysiqs128.h"
#include <gmp.h>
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

static uint64_t nanotime(clockid_t clock)
{
#ifdef __APPLE__
    if (clock == CLOCK_MONOTONIC)
        return (uint64_t)(((uint128_t)mach_absolute_time() * timebase.numer) / timebase.denom);
#endif
    struct timespec t;
    if (clock_gettime(clock, &t)) abort();
    return (uint64_t)t.tv_sec * 1000000000 + (uint64_t)t.tv_nsec;
}

static int solve(uint128_t n, const mpz_t original, unsigned long *p, unsigned long *q)
{
    uint128_t f = tinysiqs128(n);
    uint128_t g = (f > 1 && f < n) ? n / f : 0;
    int fallback = !(g > 1 && f <= ULONG_MAX && g <= ULONG_MAX && f * g == n
                     && n_is_prime((ulong)f) && n_is_prime((ulong)g));
    if (fallback) {
        fmpz_t input;
        fmpz_factor_t fac;
        fmpz_init(input);
        fmpz_set_mpz(input, original);
        fmpz_factor_init(fac);
        fmpz_factor(fac, input);
        if (fac->num != 2 || fac->exp[0] != 1 || fac->exp[1] != 1
            || !fmpz_abs_fits_ui(fac->p) || !fmpz_abs_fits_ui(fac->p + 1)) abort();
        f = fmpz_get_ui(fac->p);
        g = fmpz_get_ui(fac->p + 1);
        if (f * g != n || !n_is_prime((ulong)f) || !n_is_prime((ulong)g)) abort();
        fmpz_factor_clear(fac);
        fmpz_clear(input);
    }
    *p = (unsigned long)(f < g ? f : g);
    *q = (unsigned long)(f > g ? f : g);
    return fallback;
}

int main(void)
{
    _Static_assert(ULONG_MAX == UINT64_MAX && GMP_NUMB_BITS == 64, "requires 64-bit words");
#ifdef __APPLE__
    if (mach_timebase_info(&timebase) != KERN_SUCCESS || !timebase.denom) abort();
#endif
    flint_set_num_threads(1);
    mpz_t original;
    mpz_init(original);
    char line[192], hex[28];
    unsigned seed, id, bits, count = 0;
    unsigned long expected_p, expected_q, p, q;
    if (!fgets(line, sizeof(line), stdin)) return 2;
    puts("seed\tid\tbits\tn_hex\tmethod\tp_hex\tq_hex\tfallback\twall_ns\tcpu_ns");
    while (fgets(line, sizeof(line), stdin)) {
        if (sscanf(line,"%u %u %u %27s %lx %lx",&seed,&id,&bits,hex,&expected_p,&expected_q) != 6
            || mpz_set_str(original,hex,16) || mpz_sizeinbase(original,2) != bits
            || bits < 72 || bits > 104 || expected_p >= expected_q) abort();
        uint128_t n = ((uint128_t)mpz_getlimbn(original,1) << 64) | mpz_getlimbn(original,0);
        if ((uint128_t)expected_p * expected_q != n || !n_is_prime(expected_p)
            || !n_is_prime(expected_q)) abort();
        uint64_t cpu = nanotime(CLOCK_THREAD_CPUTIME_ID);
        uint64_t wall = nanotime(CLOCK_MONOTONIC);
        int fallback = solve(n, original, &p, &q);
        wall = nanotime(CLOCK_MONOTONIC) - wall;
        cpu = nanotime(CLOCK_THREAD_CPUTIME_ID) - cpu;
        if (p != expected_p || q != expected_q) abort();
        printf("%u\t%u\t%u\t%s\ttiny\t%lx\t%lx\t%d\t%" PRIu64 "\t%" PRIu64 "\n",
               seed,id,bits,hex,p,q,fallback,wall,cpu);
        count++;
    }
    mpz_clear(original);
    return !count || ferror(stdin) || fflush(stdout);
}
