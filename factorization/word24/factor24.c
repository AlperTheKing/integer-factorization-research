#include "factor24.h"

#include <assert.h>
#include <stdlib.h>

const char *const f24_names[F24_COUNT] = {
    "odd-spf16", "wheel-spf16", "wheel-spf8", "cofactor-dictionary"
};

static const uint8_t residues[8] = {1, 7, 11, 13, 17, 19, 23, 29};
static const uint8_t gaps[8] = {6, 4, 2, 4, 2, 4, 6, 2};
static const uint8_t rank30[30] = {
    [1] = 0, [7] = 1, [11] = 2, [13] = 3, [17] = 4, [19] = 5, [23] = 6, [29] = 7
};

size_t wheel_index(uint32_t n) {
    return (size_t)(n / 30) * 8 + rank30[n % 30];
}

uint32_t wheel_value(size_t index) {
    return (uint32_t)(index / 8 * 30) + residues[index % 8];
}

size_t wheel_slots(void) {
    size_t slots = F24_LIMIT / 30 * 8;
    for (size_t i = 0; i < 8; ++i)
        slots += residues[i] < F24_LIMIT % 30;
    return slots;
}

uint32_t odd_inverse(uint32_t x) {
    uint32_t inv = x; /* x*x == 1 modulo 8 for odd x */
    for (unsigned i = 0; i < 4; ++i)
        inv *= 2u - x * inv;
    return inv;
}

static void *zero_table(size_t count, size_t width) {
    void *p = calloc(count, width);
    if (!p) abort();
    return p;
}

enum { ROOT_LIMIT = 4096, MAX_WHEEL_PRIMES = 564 };
static uint16_t *odd_table, *wheel16;
static uint32_t inverses[2][ROOT_LIMIT / 2];

struct prime_info { uint32_t p, inv, max_quotient; };
static struct prime_info by_code[MAX_WHEEL_PRIMES];
static uint8_t *wheel8;
static unsigned prime_count;

/* Sieve only multiples p*t for wheel residues t >= p. On the byte path
   store a one-based prime index modulo 255. Zero is always the prime marker. */
static void wheel_sieve(uint16_t *wide, uint8_t *narrow) {
    unsigned id = 0;
    for (size_t i = 1; ; ++i) {
        uint32_t p = wheel_value(i);
        if (p >= ROOT_LIMIT) break;
        if (wide ? wide[i] != 0 : narrow[i] != 0) continue;
        if (narrow) {
            assert(id < MAX_WHEEL_PRIMES);
            by_code[id] = (struct prime_info){p, odd_inverse(p), UINT32_MAX / p};
        }
        uint8_t code = (uint8_t)(1 + id % 255);
        ++id;
        unsigned phase = (unsigned)i % 8;
        for (uint32_t m = p * p; m < F24_LIMIT; ) {
            size_t pos = wheel_index(m);
            if (wide) {
                if (!wide[pos]) wide[pos] = (uint16_t)p;
            } else if (!narrow[pos]) {
                narrow[pos] = code;
            }
            m += p * gaps[phase];
            phase = (phase + 1) % 8;
        }
    }
    if (narrow) prime_count = id;
}

void build_wheel_spf(uint16_t *table) {
    wheel_sieve(table, NULL);
}

size_t f24_bytes(int method) {
    switch (method) {
    case 0: return F24_LIMIT / 2 * sizeof(*odd_table) + sizeof(inverses[0]);
    case 1: return wheel_slots() * sizeof(*wheel16) + sizeof(inverses[1]);
    case 2: return wheel_slots() * sizeof(*wheel8) + sizeof(by_code);
    case 3: return cofactor_bytes();
    default: abort();
    }
}

size_t f24_peak_bytes(int method) {
    return method == 3 ? cofactor_peak_bytes() : f24_bytes(method);
}

void f24_init(int method) {
    if (method == 3) { cofactor_init(); return; }
    if (method == 2) {
        if (!wheel8) {
            wheel8 = zero_table(wheel_slots(), sizeof(*wheel8));
            wheel_sieve(NULL, wheel8);
        }
        return;
    }
    if (method == 0 && odd_table) return;
    if (method == 1 && wheel16) return;
    if (method != 0 && method != 1) abort();
    for (uint32_t p = 1; p < ROOT_LIMIT; p += 2)
        inverses[method][p / 2] = odd_inverse(p);
    if (method == 1) {
        wheel16 = zero_table(wheel_slots(), sizeof(*wheel16));
        build_wheel_spf(wheel16);
    } else {
        odd_table = zero_table(F24_LIMIT / 2, sizeof(*odd_table));
        for (uint32_t p = 3; p < ROOT_LIMIT; p += 2) {
            if (odd_table[p / 2]) continue;
            for (uint32_t m = p * p; m < F24_LIMIT; m += 2 * p)
                if (!odd_table[m / 2]) odd_table[m / 2] = (uint16_t)p;
        }
    }
}

static uint32_t peel2(uint32_t n, uint32_t *out, unsigned *count) {
    unsigned shift = (unsigned)__builtin_ctz(n);
    *count = shift;
    for (unsigned i = 0; i < shift; ++i) out[i] = 2;
    return n >> shift;
}

uint32_t peel235(uint32_t n, uint32_t *out, unsigned *count) {
    n = peel2(n, out, count);
    while (n % 3 == 0) { out[(*count)++] = 3; n /= 3; }
    while (n % 5 == 0) { out[(*count)++] = 5; n /= 5; }
    return n;
}

void f24_run(int method, uint32_t n, uint32_t *out, unsigned *count) {
    assert(n && n < F24_LIMIT);
    if (method == 3) { cofactor_run(n, out, count); return; }
    n = method == 0 ? peel2(n, out, count) : peel235(n, out, count);
    if (method == 2) {
        while (n > 1) {
            unsigned code = wheel8[wheel_index(n)];
            if (code == 0) break;
            unsigned i = code - 1;
            for (;;) {
                assert(i < prime_count);
                struct prime_info d = by_code[i];
                uint32_t quotient = n * d.inv;
                if (quotient <= d.max_quotient) {
                    out[(*count)++] = d.p;
                    n = quotient;
                    break;
                }
                i += 255;
            }
        }
    } else {
        while (n > 1) {
            uint32_t p = method == 0 ? odd_table[n / 2] : wheel16[wheel_index(n)];
            if (p == 0) break;
            out[(*count)++] = p;
            n *= inverses[method][p / 2];
        }
    }
    if (n != 1) out[(*count)++] = n;
}
