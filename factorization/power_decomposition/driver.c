#ifdef __APPLE__
#define _DARWIN_C_SOURCE 1
#endif
#define _POSIX_C_SOURCE 200809L
#include <dlfcn.h>
#include <gmp.h>
#include <inttypes.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <time.h>

#include <flint/flint.h>
#include <flint/fmpz.h>
#include <flint/fmpz_factor.h>

#include "driver.h"
typedef int (*rust_stage_fn)(mpz_ptr, mpz_srcptr, unsigned);
typedef int (*a4_fn)(mpz_srcptr);

enum method { DIRECT, FLINT_STAGE, PARI_STAGE, RUST0, RUST1, PARI_FULL };

static _Noreturn void fail(const char *msg)
{
    fprintf(stderr, "%s\n", msg);
    exit(2);
}

static uint64_t ticks(clockid_t clock)
{
#ifdef __APPLE__
    if (clock == CLOCK_MONOTONIC) return clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
#endif
    struct timespec t;
    if (clock_gettime(clock, &t) != 0) fail("clock_gettime failed");
    return (uint64_t)t.tv_sec * 1000000000 + (uint64_t)t.tv_nsec;
}

static uint64_t peak_rss(void)
{
    struct rusage u;
    if (getrusage(RUSAGE_SELF, &u) != 0) fail("getrusage failed");
#ifdef __APPLE__
    return u.ru_maxrss;
#else
    return 1024 * (uint64_t)u.ru_maxrss;
#endif
}

static void *entry_point(const char *path, const char *name)
{
    void *lib = dlopen(path, RTLD_LOCAL | RTLD_NOW);
    if (!lib) fail(dlerror());
    void *fn = dlsym(lib, name);
    if (!fn) fail(dlerror());
    return fn;
}

static unsigned long flint_stage(fmpz_t base)
{
    fmpz_t root;
    fmpz_init(root);
    unsigned long e = 1;
    while (fmpz_cmp_ui(base, 1) > 0) {
        int k = fmpz_is_perfect_power(root, base);
        if (!k) break;
        if (k < 2 || e > ULONG_MAX / (unsigned)k) fail("bad FLINT exponent");
        e *= (unsigned)k;
        fmpz_swap(base, root);
    }
    fmpz_clear(root);
    return e;
}

static int order_entries(const void *x, const void *y)
{
    const struct entry *a = x, *b = y;
    return mpz_cmp(a->p, b->p);
}

static void one_request(const char *line, enum method method, rust_stage_fn rust, a4_fn a4)
{
    uint64_t start = ticks(CLOCK_MONOTONIC);
    uint64_t cpu = ticks(CLOCK_PROCESS_CPUTIME_ID);
    mpz_t n, base, product, power;
    mpz_inits(n, base, product, power, NULL);
    fmpz_t native;
    fmpz_init(native);
    if (mpz_set_str(n, line, 16) != 0 || mpz_sgn(n) <= 0) fail("bad positive hexadecimal input");
    unsigned long e = 1;
    uint64_t stage_ns = 0;
    if (method != DIRECT && method != PARI_FULL) {
        uint64_t t = ticks(CLOCK_MONOTONIC);
        if (method == FLINT_STAGE) {
            fmpz_set_mpz(native, n);
            e = flint_stage(native);
        } else {
            long k = method == PARI_STAGE ? pp_pari(base, n) : rust(base, n, method == RUST1 ? 1 : 0);
            if (k < 1 || mpz_sgn(base) < 1) fail("power stage failed");
            e = (unsigned long)k;
        }
        stage_ns = ticks(CLOCK_MONOTONIC) - t;
    }

    uint64_t t = ticks(CLOCK_MONOTONIC);
    struct entry *items = NULL;
    slong len;
    if (method == PARI_FULL) {
        len = pp_pari_factor(&items, n);
        if (len < 0) fail("invalid full PARI factorization");
    } else {
        if (method != FLINT_STAGE)
            fmpz_set_mpz(native, method == DIRECT ? n : base);
        fmpz_factor_t fac;
        fmpz_factor_init(fac);
        fmpz_factor(fac, native);
        len = fac->num;
        if (fac->sign != 1 || len < 0) fail("incomplete FLINT output");
        items = len ? calloc((size_t)len, sizeof(*items)) : NULL;
        if (len && !items) fail("out of memory");
        for (slong i = 0; i < len; ++i) {
            mpz_init(items[i].p);
            fmpz_get_mpz(items[i].p, fac->p + i);
            if (mpz_cmp_ui(items[i].p, 2) < 0 || !fac->exp[i] || fac->exp[i] > ULONG_MAX / e)
                fail("invalid prime power returned by FLINT");
            items[i].e = e * fac->exp[i];
        }
        fmpz_factor_clear(fac);
    }
    if (len > 1) qsort(items, (size_t)len, sizeof(*items), order_entries);
    /* Accept a FLINT list with repeated factors by merging its sorted runs. */
    for (slong i = len - 1; i > 0; --i) {
        if (mpz_cmp(items[i - 1].p, items[i].p) != 0) continue;
        if (items[i - 1].e > ULONG_MAX - items[i].e) fail("multiplicity overflow");
        items[i - 1].e += items[i].e;
        items[i].e = 0;
    }
    fmpz_clear(native);
    uint64_t factor_ns = ticks(CLOCK_MONOTONIC) - t;

    t = ticks(CLOCK_MONOTONIC);
    unsigned long calls = 0;
    for (slong i = 0; i < len; ++i) {
        if (!items[i].e) continue;
        ++calls;
        int verdict = a4(items[i].p);
        if (verdict != 1 && verdict != 2) fail("A4 rejected returned factor");
    }
    uint64_t a4_ns = ticks(CLOCK_MONOTONIC) - t;
    mpz_set_ui(product, 1);
    for (slong i = 0; i < len; ++i) {
        if (!items[i].e) continue;
        mpz_pow_ui(power, items[i].p, items[i].e);
        mpz_mul(product, product, power);
    }
    if (mpz_cmp(product, n)) fail("factor powers do not reconstruct input");
    mpz_clears(n, base, product, power, NULL);
    uint64_t cpu_ns = ticks(CLOCK_PROCESS_CPUTIME_ID) - cpu;
    uint64_t wall_ns = ticks(CLOCK_MONOTONIC) - start;
    printf("row\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64
           "\t%lu\t%lu\t", wall_ns, cpu_ns, stage_ns, factor_ns, a4_ns, e, calls);
    int sep = 0;
    for (slong i = 0; i < len; ++i) {
        if (items[i].e) gmp_printf("%s%Zx^%lu", sep++ ? "," : "", items[i].p, items[i].e);
        mpz_clear(items[i].p);
    }
    free(items);
    putchar('\n');
}

int main(int argc, char **argv)
{
    if (argc != 5) fail("driver METHOD WORKERS RUST_DSO A4_DSO");
    enum method method;
    if (!strcmp(argv[1], "direct")) method = DIRECT;
    else if (!strcmp(argv[1], "flint")) method = FLINT_STAGE;
    else if (!strcmp(argv[1], "pari")) method = PARI_STAGE;
    else if (!strcmp(argv[1], "parifull")) method = PARI_FULL;
    else if (!strcmp(argv[1], "rust0")) method = RUST0;
    else if (!strcmp(argv[1], "rust1")) method = RUST1;
    else fail("unknown method");
    if (strcmp(argv[2], "1") && strcmp(argv[2], "2")) fail("workers must be 1 or 2");
    uint64_t start = ticks(CLOCK_MONOTONIC);
    if (method != PARI_FULL) flint_set_num_threads(atoi(argv[2]));
    setvbuf(stdout, NULL, _IOLBF, 0);
    if (method == PARI_STAGE || method == PARI_FULL) pp_pari_init();
    rust_stage_fn rust = NULL;
    if (method == RUST0 || method == RUST1)
        rust = (rust_stage_fn)entry_point(argv[3], "pp_rust");
    a4_fn a4 = (a4_fn)entry_point(argv[4], "a4pair_mpz");
    printf("setup\t%" PRIu64 "\t%" PRIu64 "\n", ticks(CLOCK_MONOTONIC)-start, peak_rss());
    char *line = NULL;
    size_t cap = 0;
    while (getline(&line, &cap, stdin) >= 0) {
        line[strcspn(line, "\r\n")] = 0;
        one_request(line, method, rust, a4);
    }
    if (ferror(stdin)) fail("input stream error");
    free(line);
    printf("rss\t%" PRIu64 "\n", peak_rss());
    if (method == PARI_STAGE || method == PARI_FULL) pp_pari_clear();
    flint_cleanup_master();
    return 0;
}
