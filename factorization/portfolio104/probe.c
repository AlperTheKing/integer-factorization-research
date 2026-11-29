/* Read one unprefixed hexadecimal input per line and verify every observed split. */
#include "../batch104/experiment.h"
#include <inttypes.h>
#include <stdio.h>

#ifndef PORTFOLIO_PROFILE
#error "probe.c requires PORTFOLIO_PROFILE and its instrumented service"
#endif

void service(Word n, Factors *out, unsigned method);
void service_init(void);
void service_clear(void);
extern Word portfolio_attempted, portfolio_divisor;

static void fail(size_t id, const char *message)
{
    fprintf(stderr, "input %zu: %s\n", id, message);
    exit(EXIT_FAILURE);
}

static int nibble(int c)
{
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
}

static int read_input(size_t id, Word *out)
{
    int c = fgetc(stdin);
    if (c == EOF) {
        if (ferror(stdin)) fail(id, "input read error");
        return 0;
    }
    unsigned digits = 0;
    Word n = 0;
    for (int d; (d = nibble(c)) >= 0; c = fgetc(stdin)) {
        if (++digits > 26) fail(id, "more than 26 hexadecimal digits");
        n = (n << 4) | (unsigned)d;
    }
    if (c == '\r') c = fgetc(stdin);
    if (c != '\n' && c != EOF) fail(id, "expected one hexadecimal integer per line");
    if (ferror(stdin)) fail(id, "input read error");
    if (n < ((Word)1 << 71)) fail(id, "expected a 72 to 104 bit integer");
    *out = n;
    return 1;
}

static void certify(size_t id, Word n, const Factors *f)
{
    if (!f->count || f->count > PRIME_SLOTS) fail(id, "invalid reference factor count");
    Word remaining = n;
    for (unsigned i = 0; i < f->count; ++i) {
        Word p = f->prime[i];
        unsigned e = f->exp[i];
        if (p < 2 || !e || e > 104 || !prove_prime(p)) fail(id, "reference prime certification failed");
        for (unsigned j = 0; j < i; ++j)
            if (p == f->prime[j]) fail(id, "duplicate reference factor");
        for (unsigned j = 0; j < e; ++j) {
            if (remaining % p) fail(id, "inexact reference division");
            remaining /= p;
        }
    }
    if (remaining != 1) fail(id, "reference factorization incomplete");
}

static int same_factors(const Factors *out, const Factors *ref)
{
    if (out->count != ref->count) return 0;
    uint32_t seen = 0;
    for (unsigned i = 0; i < out->count; ++i) {
        unsigned j = 0;
        while (j < ref->count && ref->prime[j] != out->prime[i]) ++j;
        if (j == ref->count || out->exp[i] != ref->exp[j] || (seen & (UINT32_C(1) << j))) return 0;
        seen |= UINT32_C(1) << j;
    }
    return 1;
}

static void print_hex(Word x)
{
    if (x >> 64) printf("%" PRIx64 "%016" PRIx64, (uint64_t)(x >> 64), (uint64_t)x);
    else printf("%" PRIx64, (uint64_t)x);
}

int main(void)
{
#if defined(PORTFOLIO_ISOGENY)
    extern int portfolio_stage;
    static const unsigned methods[] = {8, 9, 10, 11, 12, 13, 14, 15, 16, 17};
#elif defined(PORTFOLIO_CM)
    extern int portfolio_stage;
    static const unsigned methods[] = {2, 8, 9, 10, 11};
#elif defined(PORTFOLIO_SHIFT)
    static const unsigned methods[] = {8, 9, 10, 11};
#else
    static const unsigned methods[] = {7, 9, 10, 11};
#endif
    service_init();
    fputs("input_id\tn_hex\tmethod_id\tattempted_hex\tdivisor_hex\tprime_factors_hex_pow_decimal", stdout);
#ifdef PORTFOLIO_CM
    fputs("\tcm_stage", stdout);
#endif
    putchar('\n');
    size_t id = 0;
    Word n;
    while (read_input(id, &n)) {
        Factors reference = {.count = 0};
        back_factor(n, &reference, 0);
        certify(id, n, &reference);
        for (size_t i = 0; i < sizeof(methods) / sizeof(*methods); ++i) {
            Factors out = {.count = 0};
            service(n, &out, methods[i]);
            Word r = portfolio_attempted, d = portfolio_divisor;
            if (!same_factors(&out, &reference)) fail(id, "service factorization mismatch");
            if (r && (r < 2 || n % r)) fail(id, "reported residual does not divide input");
            if (d && (d <= 1 || d >= r || r % d)) fail(id, "reported divisor is not a proper split");
            printf("%zu\t", id);
            print_hex(n);
            printf("\t%u\t", methods[i]);
            print_hex(r);
            putchar('\t');
            print_hex(d);
            putchar('\t');
            for (unsigned j = 0; j < reference.count; ++j) {
                if (j) putchar(',');
                print_hex(reference.prime[j]);
                printf("^%u", (unsigned)reference.exp[j]);
            }
#ifdef PORTFOLIO_CM
            printf("\t%d", portfolio_stage);
#endif
            putchar('\n');
        }
        ++id;
    }
    proof_clear();
    service_clear();
    if (!id) fail(id, "no input integers");
    if (fflush(stdout) || ferror(stdout)) fail(id, "output write error");
    return 0;
}
