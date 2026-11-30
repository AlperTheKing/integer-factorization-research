/* Complete, single-thread balanced TIFA reference for semiprimes up to 128 bits. */
#include <flint/ulong_extras.h>
#include <tifa_factor.h>
#include <tuning.h>
#include <limits.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "reference_config.h"

_Static_assert(ULONG_MAX == UINT64_MAX && GMP_NUMB_BITS == 64, "requires 64-bit GMP/FLINT");
static pthread_mutex_t policy_lock = PTHREAD_MUTEX_INITIALIZER;
static int current_policy = -1;

/* The native table loader otherwise falls back silently on a missing file. */
static int matches_grid(const char *dir)
{
    const char suffix[] = "/siqs.tuning";
    size_t length = strlen(dir);
    if (length > SIZE_MAX - sizeof(suffix)) return 0;
    char *path = malloc(length + sizeof(suffix));
    if (!path) return 0;
    memcpy(path, dir, length);
    memcpy(path + length, suffix, sizeof(suffix));
    FILE *f = fopen(path, "rb");
    free(path);
    if (!f) return 0;
    unsigned char data[sizeof(sunit_grid_bytes) + 1];
    size_t count = fread(data, 1, sizeof(data), f);
    int good = !ferror(f) && count == sizeof(sunit_grid_bytes)
        && memcmp(data, sunit_grid_bytes, sizeof(sunit_grid_bytes)) == 0;
    fclose(f);
    return good;
}

static int select_policy(int narrow)
{
    if (current_policy == narrow) return 1;
    if (narrow) {
        const char *dir = getenv("SUNIT_GRID_DIR");
        if (!dir || !dir[0]) dir = SUNIT_DEFAULT_GRID_DIR;
        if (!matches_grid(dir)) return 0;
        tifa_tuning_set_dir(dir);
        tuning_row_t row;
        if (!tifa_tuning_get_row("siqs", TIFA_TUNING_NCOLS_SIQS, 72,
                                 TIFA_TUNING_INTERP_SIQS, &row)) {
            current_policy = -1;
            return 0;
        }
    } else {
        /* An explicit empty override disables runtime and baked tables. */
        tifa_tuning_set_dir("");
    }
    current_policy = narrow;
    return 1;
}

/* The caller owns separate NUL-terminated input and 40-byte output buffers.
   Returns the smaller certified word prime of two distinct prime factors. */
int sunit_reference(const char *n_hex, char factor_hex[40])
{
    if (!factor_hex) return 0;
    factor_hex[0] = '\0';
    if (!n_hex) return 0;
    if (n_hex[0] == '0' && (n_hex[1] == 'x' || n_hex[1] == 'X')) n_hex += 2;
    while (*n_hex == '0') n_hex++;
    size_t digits = strspn(n_hex, "0123456789abcdefABCDEF");
    if (digits == 0 || digits > 32 || n_hex[digits] != '\0') return 0;
    mpz_t n;
    mpz_init_set_str(n, n_hex, 16);
    size_t bits = mpz_sizeinbase(n, 2);
    int ok = 0;
    pthread_mutex_lock(&policy_lock);
    if (select_policy(bits >= 72 && bits <= 104)) {
        mpz_array_t *factors = alloc_mpz_array(8);
        uint32_array_t *multiplicities = alloc_uint32_array(8);
        const tifa_options_t options = {.threads=1, .hint=TIFA_FACTOR_BALANCED};
        ecode_t status = tifa_factor(factors, multiplicities, n, FIND_COMPLETE_FACTORIZATION, &options);
        if (status == COMPLETE_FACTORIZATION_FOUND && factors->length == 2
            && multiplicities->length == 2 && multiplicities->data[0] == 1
            && multiplicities->data[1] == 1 && mpz_fits_ulong_p(factors->data[0])
            && mpz_fits_ulong_p(factors->data[1])) {
            unsigned long p = mpz_get_ui(factors->data[0]), q = mpz_get_ui(factors->data[1]);
            __uint128_t words = ((__uint128_t)mpz_getlimbn(n, 1) << 64) | mpz_getlimbn(n, 0);
            ok = p != q && (__uint128_t)p*q == words && n_is_prime(p) && n_is_prime(q);
            if (ok) snprintf(factor_hex, 40, "%lx", p < q ? p : q);
        }
        free_mpz_array(factors);
        free_uint32_array(multiplicities);
    }
    pthread_mutex_unlock(&policy_lock);
    mpz_clear(n);
    return ok;
}
