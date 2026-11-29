#define _POSIX_C_SOURCE 200809L
#include "../batch104/experiment.h"
#include <flint/fmpz.h>
#include <flint/fmpz_factor.h>
#include <inttypes.h>
#include <stdio.h>
#include <time.h>

enum {
    NATIVE_FLINT, NATIVE_PARI,
#if defined(PORTFOLIO_CM) && !defined(PORTFOLIO_ISOGENY)
    EDWARDS_ONE,
#else
    DIRECT_KMPQS,
#endif
    YAFU_SIZE, EDWARDS_DEFAULT,
    SMALL_FACTOR_ROUTE, WIDTH_ROUTE,
#if defined(PORTFOLIO_ISOGENY)
    FOUR_CURVES, CM2_FOLDED, CM2_SQUARE, CM3_FOLDED, CM3_SQUARE,
    ISO2_ORDINARY, ISO2_MAP, ISO2_LONG, ISO3_ORDINARY, ISO3_MAP, ISO3_LONG, METHODS
#elif defined(PORTFOLIO_CM)
    FOUR_CURVES, CM2_LINEAR, CM2_FOLDED, CM3_LINEAR, CM3_FOLDED, METHODS
#elif defined(PORTFOLIO_SHIFT)
    FOUR_CURVES, LINEAR_TRACE, SQUARE_TRACE, DICKSON_TRACE, LEARNED_TRACE, METHODS
#else
    DIRECT_SIQS, FOUR_CURVES, LIBRARY_PP1,
    TRACE_GENERIC, TRACE_MINUS_THREE, METHODS
#endif
};
enum { SIZE_POLICY = 2, PORTFOLIO_BACKEND = 20 };
static const char *const names[METHODS] = {
    "FLINT", "PARI",
#if defined(PORTFOLIO_CM) && !defined(PORTFOLIO_ISOGENY)
    "one-Edwards-then-size",
#else
    "direct-KMPQS",
#endif
    "YAFU-size-KMPQS", "Edwards-default-KMPQS",
#if defined(PORTFOLIO_ISOGENY)
    "small-factor-aware", "width-prefix", "four-curves-KMPQS",
    "CM2-folded", "CM2-square-index", "CM3-folded", "CM3-square-index",
    "iso2-ordinary", "iso2-mapped", "iso2-wide", "iso3-ordinary", "iso3-mapped", "iso3-wide"
#elif defined(PORTFOLIO_CM)
    "small-factor-aware", "width-prefix", "four-curves-KMPQS",
    "CM2-ordinary", "CM2-folded", "CM3-ordinary", "CM3-folded"
#elif defined(PORTFOLIO_SHIFT)
    "small-factor-aware", "width-prefix", "four-curves-KMPQS", "linear-2over7",
    "quadratic-zero", "quadratic-Dickson", "quadratic-trained"
#else
    "small-factor-aware", "width-prefix", "direct-SIQS", "four-curves-KMPQS",
    "FLINT-pp1-then-size", "trace-generic-then-size", "trace-minus3-then-size"
#endif
};
void siqs_init(void);
void siqs_clear(void);
unsigned siqs_parts(Word n, Word parts[PRIME_SLOTS]);
Word torus_split(Word n, unsigned numerator);
#ifdef PORTFOLIO_CM
#include "tinyecm_edw.h"
Word cm_split_detail(Word n, unsigned x0, int folded, int *stage);
#ifdef PORTFOLIO_ISOGENY
Word cm_square_index(Word n, unsigned x0, int *stage);
Word cm_minus2_split(Word n, unsigned x0, unsigned mode, int *stage);
#else
static Word one_edwards(Word n)
{
    mpz_t input, factor;
    mpz_inits(input, factor, NULL);
    word_to_mpz(input, n);
    int stage = 0;
    int found = tecm_edw_one_curve(input, TECM_EDW_TABLE, 70, 1750, factor, &stage);
    Word d = found && mpz_cmp_ui(factor, 1) > 0 && mpz_cmp(factor, input) < 0
           ? word_from_mpz(factor) : 0;
    mpz_clears(input, factor, NULL);
    return d;
}
#endif
#endif
#ifdef PORTFOLIO_SHIFT
/* select_shift.py, training seed 363637, candidates 0 through 63. */
enum { TRAINED_SHIFT = 32 };
Word torus_quadratic(Word n, int shift);
#endif

static uint64_t wall_ns(void)
{
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t)) abort();
    return (uint64_t)t.tv_sec * UINT64_C(1000000000) + t.tv_nsec;
}

void service_init(void)
{
    uint64_t start = wall_ns();
    back_init();
    uint64_t native = wall_ns();
    batch_init();
    uint64_t tree = wall_ns();
    qs_init();
    uint64_t qs = wall_ns();
    siqs_init();
    uint64_t siqs = wall_ns();
    printf("# setup_wall_ns native=%" PRIu64 " tree=%" PRIu64
           " kmpqs=%" PRIu64 " siqs=%" PRIu64 " tree_initial_bytes=%zu\n",
           native-start, tree-native, qs-tree, siqs-qs, batch_owned_bytes());
}

void service_clear(void)
{
    siqs_clear(); qs_clear(); batch_clear(); back_clear();
}

const char *service_name(unsigned method)
{
    if (method >= METHODS) abort();
    return names[method];
}

#if !defined(PORTFOLIO_SHIFT) && !defined(PORTFOLIO_CM)
static Word flint_pp1(Word n)
{
    fmpz_t z, f;
    fmpz_init(z);
    fmpz_init(f);
    fmpz_set_uiui(z, (ulong)(n >> 64), (ulong)n);
    Word d = 0;
    if (fmpz_factor_pp1(f, z, 64, 40, 3) && fmpz_cmp_ui(f, 1) > 0 && fmpz_cmp(f,z) < 0) {
        ulong hi, lo;
        fmpz_get_uiui(&hi, &lo, f);
        d = ((Word)hi << 64) | lo;
    }
    fmpz_clear(f);
    fmpz_clear(z);
    return d;
}
#endif

#ifdef PORTFOLIO_PROFILE
Word portfolio_attempted, portfolio_divisor;
#ifdef PORTFOLIO_CM
int portfolio_stage;
#endif
static void record_first(Word n, Word d)
{
    if (!portfolio_attempted) {
        portfolio_attempted = n;
        portfolio_divisor = d;
    }
}
#else
#define record_first(n,d) ((void)0)
#endif

void portfolio_rough(Word n, Factors *out, unsigned method)
{
    if (n <= UINT64_MAX) {
        ecm_rough(n, out, 1);
        return;
    }
    if (ecm_rough_prime(n)) {
        factor_add(out, n, 1);
        return;
    }
    Word d;
#if defined(PORTFOLIO_ISOGENY)
    int stage = 0;
    if (method == CM2_FOLDED || method == CM3_FOLDED)
        d = cm_split_detail(n, method == CM2_FOLDED ? 2 : 3, 1, &stage);
    else if (method == CM2_SQUARE || method == CM3_SQUARE)
        d = cm_square_index(n, method == CM2_SQUARE ? 2 : 3, &stage);
    else if (method >= ISO2_ORDINARY && method <= ISO3_LONG)
        d = cm_minus2_split(n, method < ISO3_ORDINARY ? 2 : 3,
                            (method - ISO2_ORDINARY) % 3, &stage);
    else abort();
#ifdef PORTFOLIO_PROFILE
    portfolio_stage = stage;
#endif
#elif defined(PORTFOLIO_CM)
    if (method == EDWARDS_ONE) {
        d = one_edwards(n);
    } else if (method >= CM2_LINEAR && method <= CM3_FOLDED) {
        int stage = 0;
        d = cm_split_detail(n, method < CM3_LINEAR ? 2 : 3,
                            method == CM2_FOLDED || method == CM3_FOLDED, &stage);
#ifdef PORTFOLIO_PROFILE
        portfolio_stage = stage;
#endif
    } else abort();
#elif defined(PORTFOLIO_SHIFT)
    if (method == LINEAR_TRACE) d = torus_split(n, 2);
    else if (method == SQUARE_TRACE) d = torus_quadratic(n, 0);
    else if (method == DICKSON_TRACE) d = torus_quadratic(n, -2);
    else if (method == LEARNED_TRACE) d = torus_quadratic(n, TRAINED_SHIFT);
    else abort();
#else
    if (method == DIRECT_SIQS) {
        Word parts[PRIME_SLOTS];
        unsigned count = siqs_parts(n, parts);
        record_first(n, count ? parts[0] : 0);
        if (!count) {
            back_rough(n, out, 0);
            return;
        }
        for (unsigned i = 0; i < count; ++i)
            portfolio_rough(parts[i], out, method);
        return;
    }
    if (method == LIBRARY_PP1) d = flint_pp1(n);
    else if (method == TRACE_GENERIC || method == TRACE_MINUS_THREE)
        d = torus_split(n, method == TRACE_GENERIC ? 6 : 2);
    else abort();
#endif
    if (d <= 1 || d >= n || n % d) d = 0;
    record_first(n, d);
    if (!d) {
        qs_policy_composite(n, out, SIZE_POLICY);
        return;
    }
    qs_policy_rough(d, out, SIZE_POLICY);
    qs_policy_rough(n / d, out, SIZE_POLICY);
}

void service(Word n, Factors *out, unsigned method)
{
    if (!n || n >> 104 || method >= METHODS) abort();
    out->count = 0;
#ifdef PORTFOLIO_PROFILE
    portfolio_attempted = portfolio_divisor = 0;
#ifdef PORTFOLIO_CM
    portfolio_stage = 0;
#endif
#endif
    if (method == NATIVE_FLINT || method == NATIVE_PARI) {
        back_factor(n, out, method == NATIVE_PARI);
        return;
    }
    /* All specialized services pay for the same one-input P mod n. */
    static const unsigned backend[METHODS] = {
#if defined(PORTFOLIO_ISOGENY)
        0, 1, 11, 12, 14, 19, 18, 16, PORTFOLIO_BACKEND + CM2_FOLDED,
        PORTFOLIO_BACKEND + CM2_SQUARE, PORTFOLIO_BACKEND + CM3_FOLDED,
        PORTFOLIO_BACKEND + CM3_SQUARE, PORTFOLIO_BACKEND + ISO2_ORDINARY,
        PORTFOLIO_BACKEND + ISO2_MAP, PORTFOLIO_BACKEND + ISO2_LONG,
        PORTFOLIO_BACKEND + ISO3_ORDINARY, PORTFOLIO_BACKEND + ISO3_MAP,
        PORTFOLIO_BACKEND + ISO3_LONG
#elif defined(PORTFOLIO_CM)
        0, 1, PORTFOLIO_BACKEND + EDWARDS_ONE, 12, 14, 19, 18, 16,
        PORTFOLIO_BACKEND + CM2_LINEAR, PORTFOLIO_BACKEND + CM2_FOLDED,
        PORTFOLIO_BACKEND + CM3_LINEAR, PORTFOLIO_BACKEND + CM3_FOLDED
#elif defined(PORTFOLIO_SHIFT)
        0, 1, 11, 12, 14, 19, 18, 16, PORTFOLIO_BACKEND + LINEAR_TRACE,
        PORTFOLIO_BACKEND + SQUARE_TRACE, PORTFOLIO_BACKEND + DICKSON_TRACE,
        PORTFOLIO_BACKEND + LEARNED_TRACE
#else
        0, 1, 11, 12, 14, 19, 18, PORTFOLIO_BACKEND + DIRECT_SIQS, 16,
        PORTFOLIO_BACKEND + LIBRARY_PP1, PORTFOLIO_BACKEND + TRACE_GENERIC,
        PORTFOLIO_BACKEND + TRACE_MINUS_THREE
#endif
    };
    batch_factor(&n, out, 1, 0, backend[method]);
}
