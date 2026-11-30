/* Cancellable scalar YAFU twisted Edwards adapter. The accepted domain and
   per-input seed are identical to the frozen "smalledw" reference. */
#include <stdint.h>
#include <string.h>
#include <gmp.h>

typedef int (*stop_function)(void *);
extern int edwards_cancellable(mpz_t, mpz_t, int, uint64_t *, stop_function, void *);

static uint64_t mix64(uint64_t x) {
    x ^= x >> 30;
    x *= UINT64_C(0xbf58476d1ce4e5b9);
    x ^= x >> 27;
    x *= UINT64_C(0x94d049bb133111eb);
    return x ^ (x >> 31);
}

__attribute__((visibility("default")))
int race_edwards(const char *hex, char *out, stop_function stop, void *arg) {
    if (!out) return -1;
    out[0] = 0;
    if (!hex) return -1;
    const size_t len = strlen(hex);
    if (!len || len > 32 || strspn(hex, "0123456789abcdefABCDEF") != len) return -1;
    mpz_t n, f;
    mpz_inits(n, f, NULL);
    int status = -1;
    if (mpz_set_str(n, hex, 16) || mpz_even_p(n) || mpz_sizeinbase(n, 2) < 72) goto done;
    if (stop && stop(arg)) { status = 0; goto done; }
    uint64_t seed = mix64(mpz_getlimbn(n, 0) ^
        mix64(mpz_getlimbn(n, 1) + UINT64_C(0x9e3779b97f4a7c15)));
    status = edwards_cancellable(n, f, 0, &seed, stop, arg);
    if (status == -2) { status = 0; goto done; }
    if (status == 1) {
        if (mpz_cmp_ui(f, 1) <= 0 || mpz_cmp(f, n) >= 0 || !mpz_divisible_p(n, f)) status = -1;
        else mpz_get_str(out, 16, f);
    }
done:
    mpz_clears(n, f, NULL);
    return status;
}
