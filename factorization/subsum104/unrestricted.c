/* Untimed oracle for the actual search.c trace. Build with -DSSS_TRACE and
   link search.c, valuation.c, FLINT, GMP and libm. Add -DSSS_ROOT_TRACE and
   all_roots.c for modes 4 and 5. Pass MODE DRAWS; stdin contains one
   72..104-bit synthetic n (unprefixed hex) per line. */
#include "subsum.h"
#include <flint/fmpz.h>
#include <flint/fmpz_factor.h>
#include <flint/ulong_extras.h>
#include <inttypes.h>
#include <stdio.h>
#include <string.h>

#ifndef SSS_TRACE
#error "the unrestricted oracle requires a trace build of search.c"
#endif
_Static_assert(FLINT_BITS == 64, "64-bit FLINT is required");

typedef struct { Word p; unsigned exponent; } Factor;
static SssBase base;
static unsigned mode, current_draw;
static uint64_t m, occurrences, inv[SSS_FB], limit[SSS_FB];
static uint8_t known[SSS_FB];

static void fail(const char *msg)
{
    fprintf(stderr, "unrestricted oracle: %s\n", msg);
    exit(1);
}

static void hex(Word x)
{
    if (x >> 64) printf("%" PRIx64 "%016" PRIx64, (uint64_t)(x >> 64), (uint64_t)x);
    else printf("%" PRIx64, (uint64_t)x);
}

/* The private proven-prime checks cover both one- and two-limb FLINT
   outputs. Caller separately checks that the complete list divides to 1. */
static unsigned factor_rest(Word z, Factor *out)
{
    if (z == 1) return 0;
    if (z <= UINT64_MAX) {
        n_factor_t f;
        n_factor(&f, (ulong)z, 1);
        for (int j = 0; j < f.num; ++j) {
            if (!n_is_prime(f.p[j])) fail("word residual has a nonprime label");
            out[j] = (Factor){f.p[j], (unsigned)f.exp[j]};
        }
        return (unsigned)f.num;
    }
    fmpz_t n;
    fmpz_factor_t f;
    fmpz_init(n);
    fmpz_set_uiui(n, (ulong)(z >> 64), (ulong)z);
    fmpz_factor_init(f);
    fmpz_factor(f, n);
    if (f->num < 1 || f->num > 32) fail("invalid large residual split");
    unsigned count = (unsigned)f->num;
    for (unsigned i = 0; i < count; ++i) {
        ulong hi, lo;
        if (!fmpz_is_prime(f->p + i)) fail("large residual has a nonprime label");
        fmpz_get_uiui(&hi, &lo, f->p + i);
        out[i] = (Factor){((Word)hi << 64) | lo, (unsigned)f->exp[i]};
    }
    fmpz_factor_clear(f);
    fmpz_clear(n);
    return count;
}

static void candidate(int64_t offset)
{
    __int128 y = (__int128)base.ceil_root + offset;
    Word mag_y = (Word)(y < 0 ? -y : y);
    if (mag_y > UINT64_MAX) fail("source exceeds exact square width");
    Word square = mag_y * mag_y;
    int neg = square < base.n;
    Word magnitude = neg ? base.n - square : square - base.n;
    if (!magnitude || !m || magnitude % m) fail("invalid polynomial quotient");
    Word rest = magnitude / m;
    uint8_t exps[SSS_FB];
    memcpy(exps, known, sizeof(exps));
    uint64_t lo = (uint64_t)rest;
    unsigned twos = lo ? (unsigned)__builtin_ctzll(lo) : 64u + (unsigned)__builtin_ctzll((uint64_t)(rest >> 64));
    exps[0] = (uint8_t)twos;
    rest >>= twos;
    unsigned i = 1;
    while (rest > UINT64_MAX && i < SSS_FB) {
        unsigned p = base.p[i];
        while (rest % p == 0) { rest /= p; ++exps[i]; }
        ++i;
    }
    if (rest <= UINT64_MAX) {
        uint64_t z = (uint64_t)rest;
        for (; i < SSS_FB && z > 1; ++i) {
            uint64_t q;
            while ((q = z * inv[i]) <= limit[i]) { ++exps[i]; z = q; }
        }
        rest = z;
    }
    Factor remaining[32], all[32];
    unsigned count = 0, rough = factor_rest(rest, remaining);
    for (unsigned j = 0; j < SSS_FB; ++j) {
        if (!exps[j]) continue;
        if (count == 32) fail("factor capacity");
        all[count++] = (Factor){base.p[j], exps[j]};
    }
    if (rough > 32 - count) fail("factor capacity");
    for (unsigned j = 0; j < rough; ++j) {
        if (remaining[j].p <= base.p[SSS_FB - 1]) fail("small factor left in rough residual");
        all[count++] = remaining[j];
    }
    Word check = magnitude;
    for (unsigned j = 0; j < count; ++j) {
        Word p = all[j].p;
        if (!all[j].exponent || all[j].exponent > 127) fail("exponent outside supported range");
        for (unsigned k = 0; k < j; ++k)
            if (all[k].p == p) fail("unmerged prime factor");
        for (unsigned k = 0; k < all[j].exponent; ++k) {
            if (check % p) fail("proposed prime power fails exact division");
            check /= p;
        }
    }
    if (check != 1) fail("factorization incomplete");
    ++occurrences;
    printf("R %u ", current_draw);
    hex(mag_y);
    printf(" %d", neg);
    for (unsigned j = 0; j < count; ++j) {
        putchar(' '); hex(all[j].p); printf("^%u", all[j].exponent);
    }
    putchar('\n');
}

void sss_trace_progression(unsigned draw, unsigned flip, unsigned dropped,
                           const unsigned selected[SSS_CHOSEN], uint64_t M, uint64_t modulus, int64_t center)
{
    (void)flip;
    current_draw = draw + 1;
    m = modulus;
    memset(known, 0, sizeof(known));
    Word check = 1;
    for (unsigned j = 0; j < SSS_CHOSEN; ++j)
        if (selected[j] != dropped) { check *= base.p[selected[j]]; ++known[selected[j]]; }
    if (check != m || M % m) fail("CRT seed product mismatch");
    if (mode == 3)
        for (int t = -256; t <= 256; ++t) {
            __int128 offset = (__int128)center + (__int128)m * t;
            if (offset < INT64_MIN || offset > INT64_MAX) fail("progression offset overflow");
            candidate((int64_t)offset);
        }
}

void sss_trace_candidate(int64_t offset, unsigned hits)
{
    if (mode == 3 || hits < 3) fail("unexpected thresholded candidate");
    candidate(offset);
}

static Word discard(void *ctx, Word source, int negative, const uint8_t exps[SSS_FB], unsigned large)
{
    (void)ctx; (void)source; (void)negative; (void)exps; (void)large;
    return 0;
}

#ifdef SSS_ROOT_TRACE
static Word all_offsets(void *ctx, unsigned mask, uint64_t modulus, int64_t center)
{
    const unsigned *selected = ctx;
    memset(known, 0, sizeof(known));
    Word product = 1;
    for (unsigned j = 0; j < SSS_CHOSEN; ++j) {
        if (mask & (1u << j)) {
            product *= base.p[selected[j]];
            ++known[selected[j]];
        }
    }
    if (product != modulus) fail("expanded root modulus mismatch");
    m = modulus;
    printf("G %u %" PRIu64 " %" PRId64 "\n", mask, m, center);
    for (int t = -256; t <= 256; ++t) {
        __int128 offset = (__int128)center + (__int128)m*t;
        if (offset < INT64_MIN || offset > INT64_MAX) fail("expanded offset overflow");
        candidate((int64_t)offset);
    }
    return 0;
}
#endif

int main(int argc, char **argv)
{
    if (argc != 3 || strlen(argv[1]) != 1 || argv[1][0] < '0' || argv[1][0] > '5' ||
        (strcmp(argv[2], "1") && strcmp(argv[2], "8"))) fail("expected MODE DRAWS");
    mode = (unsigned)(argv[1][0] - '0');
    unsigned draws = (unsigned)(argv[2][0] - '0');
    if (mode >= 2 && draws != 1) fail("only modes 0 and 1 accept eight draws");
    char line[32];
    while (fgets(line, sizeof(line), stdin)) {
        size_t len = strcspn(line, "\n");
        if (!len || len > 26 || line[len] != '\n') fail("one unprefixed hex integer required per line");
        Word n = 0;
        for (size_t i = 0; i < len; ++i) {
            unsigned c = (unsigned char)line[i], d;
            if (c >= '0' && c <= '9') d = c - '0';
            else if (c >= 'a' && c <= 'f') d = c - 'a' + 10;
            else if (c >= 'A' && c <= 'F') d = c - 'A' + 10;
            else { fail("hex digit expected"); return 1; }
            n = (n << 4) | d;
        }
        if (n < ((Word)1 << 71) || sss_base(&base, n)) fail("input outside frozen rough corpus");
        for (unsigned i = 0; i < SSS_FB; ++i) {
            uint64_t p = base.p[i];
            if (!n_is_prime(p)) fail("nonprime base entry");
            if (!i) continue;
            uint64_t a = 1;
            for (unsigned k = 0; k < 6; ++k) a *= 2 - p*a;
            inv[i] = a; limit[i] = UINT64_MAX / p;
        }
        fputs("N ", stdout); hex(n); putchar('\n');
        occurrences = 0;
        SssStats stats = {0};
        if (mode >= 4) {
#ifdef SSS_ROOT_TRACE
            uint64_t state = sss_draw_seed(n);
            unsigned selected[SSS_CHOSEN];
            sss_draw_next(&state, selected);
            current_draw = 1;
            stats.draws = 1;
            if (sss_visit_roots(&base, selected, mode, &stats, all_offsets, selected) ||
                stats.capacity_drops || stats.progressions != (mode == 4 ? 48u : 81u) ||
                occurrences != stats.progressions*513) fail("expanded root set incomplete");
#else
            fail("rebuild with -DSSS_ROOT_TRACE and all_roots.c for expanded modes");
#endif
        } else if (sss_generate(&base, mode, draws, &stats, discard, NULL) || stats.candidates != occurrences)
            fail("trace count disagrees with generator");
        printf("E %" PRIu64 " %" PRIu64 " %" PRIu64 "\n", stats.draws, stats.progressions, occurrences);
        if (fflush(stdout)) fail("output failed");
    }
    if (ferror(stdin) || ferror(stdout)) fail("stream failure");
    return 0;
}
