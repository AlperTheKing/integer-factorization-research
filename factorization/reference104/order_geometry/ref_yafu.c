/* Adapter for unmodified scalar YAFU factor-finding routines on 72–128-bit
 * odd inputs. Caller provides at least 33 bytes for a hexadecimal divisor. */
#include <gmp.h>
#include <pthread.h>
#include <stdint.h>
#include <string.h>
#include "tinyecm.h"
#include "tinyecm_edw.h"
#include "kmpqs.h"

extern int factor_tiny(mpz_t, mpz_t *, uint64_t *, uint64_t, uint64_t *);

static pthread_once_t table_once = PTHREAD_ONCE_INIT;
static uint64_t primes[1230];  /* 1229 primes below 10,000 plus a sentinel */
static uint64_t prime_count;
static mpz_t primorial;

static void init_table(void) {
    unsigned char composite[10000] = {0};
    for (unsigned p = 2; p < 10000; ++p) {
        if (composite[p]) continue;
        primes[prime_count++] = p;
        for (unsigned k = p*p; k < 10000; k += p) composite[k] = 1;
    }
    primes[prime_count] = 10007;  /* upstream reads the value before the bound */
    mpz_init(primorial);
    mpz_primorial_ui(primorial, 9973);
}

static uint64_t mix64(uint64_t x) {
    x ^= x >> 30;
    x *= UINT64_C(0xbf58476d1ce4e5b9);
    x ^= x >> 27;
    x *= UINT64_C(0x94d049bb133111eb);
    return x ^ (x >> 31);
}

static int small_factor(mpz_srcptr n, mpz_ptr f) {
    mpz_gcd(f, n, primorial);
    if (mpz_cmp_ui(f, 1) == 0) return 0;
    if (mpz_cmp(f, n) < 0) return 1;
    for (size_t i = 0; i < prime_count; ++i) {
        if (mpz_divisible_ui_p(n, primes[i])) {
            mpz_set_ui(f, primes[i]);
            return 1;
        }
    }
    return -1;
}

static int power_factor(mpz_srcptr n, mpz_ptr f, size_t bits) {
    if (!mpz_perfect_power_p(n)) return 0;
    for (size_t e = 2; e < bits; ++e)
        if (mpz_root(f, n, e)) return 1;
    return -1;
}


static int full_factor(mpz_t n, mpz_t f, uint64_t *seed) {
    mpz_t work, parts[128], product;
    mpz_init_set(work, n);
    int count = factor_tiny(work, parts, primes, prime_count, seed);
    mpz_clear(work);
    if (count < 0 || count > 128) return -1;
    mpz_init_set_ui(product, 1);
    for (int i = 0; i < count; ++i) {
        mpz_mul(product, product, parts[i]);
        if (i == 0) mpz_set(f, parts[i]);
        mpz_clear(parts[i]);
    }
    int hit = count >= 2 && mpz_cmp(product, n) == 0;
    mpz_clear(product);
    return hit;
}

static int qs_factor(mpz_t n, mpz_t f) {
    int hit = small_factor(n, f);
    if (hit) return hit;
    if (mpz_probab_prime_p(n, 1)) return 0;
    mpz_t *parts = NULL;
    int count = kmpqs_factor(n, 128, &parts);
    if (count == KMPQS_ERR_INTERNAL) return -1;
    if (count < 2) return 0;
    if (!parts) return -1;
    mpz_set(f, parts[0]);
    return 1;
}

enum arm { TECM, EDW, ONE, FOUR, PRE, KMPQS, AUTO };
static int method(const char *s) {
    static const char *const names[] = {
        "smalltecm", "smalledw", "smallone", "smallfour", "smallpre", "smallkmpqs", "smallauto"
    };
    for (unsigned i = 0; i < sizeof(names)/sizeof(names[0]); ++i)
        if (!strcmp(s, names[i])) return (int)i;
    return -1;
}

__attribute__((visibility("default")))
int cross_probe(const char *stage, const char *text, char *out) {
    if (!out) return -1;
    out[0] = 0;
    if (!stage || !text) return -1;
    const int arm = method(stage);
    size_t length = strlen(text);
    if (arm < 0 || !length || length > 32 ||
        strspn(text, "0123456789abcdefABCDEF") != length) return -1;
    mpz_t n, f;
    mpz_inits(n, f, NULL);
    mpz_set_str(n, text, 16);
    size_t bits = mpz_sizeinbase(n, 2);
    int result = -1;
    if (bits < 72 || !mpz_odd_p(n)) goto done;
    uint64_t seed = mix64(mpz_getlimbn(n,0) ^
                          mix64(mpz_getlimbn(n,1) + UINT64_C(0x9e3779b97f4a7c15)));
    if (arm >= PRE) {
        if (pthread_once(&table_once, init_table)) goto done;
        if (arm == PRE) result = small_factor(n, f);
        else {
            result = power_factor(n, f, bits);
            if (!result) result = arm == AUTO ? full_factor(n, f, &seed) : qs_factor(n, f);
        }
    } else if (arm == TECM) result = getfactor_tecm(n, f, 0, &seed);
    else if (arm == EDW) result = getfactor_tecm_edw(n, f, 0, &seed);
    else {
        result = 0;
        for (unsigned i = 0; i < (arm == FOUR ? 4u : 1u) && !result; ++i) {
            int where;
            result = tecm_edw_one_curve(n, TECM_EDW_TABLE | i, 125, 3125, f, &where);
        }
    }

    if (result == 1) {
        if (mpz_cmp_ui(f,1) <= 0 || mpz_cmp(f,n) == 0) result = 0;
        else if (mpz_cmp(f,n) > 0 || !mpz_divisible_p(n,f)) result = -1;
        else mpz_get_str(out,16,f);
    }
done:
    mpz_clears(n, f, NULL);
    return result;
}
