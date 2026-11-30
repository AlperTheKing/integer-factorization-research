/* Exact stock TIFA 0.5.2 control. The test harness alone requests a second
 * pass through the public certificate checker or deliberately invalid options. */
#include <stdint.h>
#include <stdlib.h>
#include <gmp.h>
#include <flint/fmpz.h>
#include "factor_u64.h"
#include "prime_cert.h"

static int exact(uint64_t hi, uint64_t lo, int audit, int invalid, int *route) {
    if (hi == 0 && !invalid) {
        if (route) *route = 3;
        return is_prime_u64(lo);
    }
    const uint64_t words[] = {lo, hi};
    mpz_t n;
    mpz_init(n);
    mpz_import(n, 2, -1, sizeof(lo), 0, 0, words);
    tifa_options_t opts = { .threads = 1 };
    if (invalid) opts.reserved[0] = 1;
    prime_cert_t *cert = alloc_prime_cert();
    const prime_cert_status_t result = tifa_prove_prime(cert, n, &opts);
    if (route) *route = result;
    int prime;
    switch (result) {
        case PRIME_PROVEN:
            prime = 1;
            if (audit && !tifa_check_prime_cert(cert, n)) abort();
            break;
        case NOT_PRIME:
            prime = 0;
            break;
        case PRIME_NOT_PROVEN: {
            fmpz_t x;
            fmpz_init(x);
            fmpz_set_mpz(x, n);
            prime = fmpz_is_prime(x);
            fmpz_clear(x);
            break;
        }
        default:
            abort();
    }
    free_prime_cert(cert);
    mpz_clear(n);
    return prime;
}

int stockproof_prime(uint64_t hi, uint64_t lo) {
    return exact(hi, lo, 0, 0, NULL);
}

int stockproof_audit(uint64_t hi, uint64_t lo, int invalid, int *route) {
    return exact(hi, lo, 1, invalid, route);
}
