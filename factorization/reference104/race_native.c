/* Two independent factoring paths for synthetic, odd two-prime inputs up
 * to 128 bits. The caller supplies 80-byte buffers for hexadecimal output. */
#include <gmp.h>
#include <flint/fmpz.h>
#include <stdbool.h>
#include <stdint.h>
#include <string.h>
#include <time.h>
#include "tifa_factor.h"
#include "stopping.h"

/* Exposed by the experiment's private build of tifa_factor.c. The schedule
 * and its eager immutable plans are shared with the stock general policy. */
extern bool race_native_prepass(mpz_ptr factor, mpz_srcptr n);

typedef int (*stop_function)(void *);

typedef struct {
    stop_function check;
    void *arg;
} stop_request;

static bool stop_requested(void *data) {
    const stop_request *request = data;
    return request->check && request->check(request->arg) != 0;
}

static bool parse_hex(mpz_ptr n, const char *text) {
    if (!text) return false;
    const size_t len = strlen(text);
    return len > 0 && len <= 32 && strspn(text, "0123456789abcdefABCDEF") == len
        && mpz_set_str(n, text, 16) == 0 && mpz_cmp_ui(n, 1) > 0;
}

static bool proper_factor(mpz_srcptr n, mpz_srcptr f) {
    return mpz_cmp_ui(f, 1) > 0 && mpz_cmp(f, n) < 0 && mpz_divisible_p(n, f);
}

static int complete(const char *hex, char *out, tifa_factor_hint_t hint,
                    unsigned workers, stop_function stop, void *arg) {
    if (!out || workers == 0) return -1;
    out[0] = '\0';
    stop_request request = {stop, arg};
    if (stop_requested(&request)) return 0;
    mpz_t n;
    mpz_init(n);
    if (!parse_hex(n, hex) || mpz_even_p(n)) {
        mpz_clear(n);
        return -1;
    }
    const tifa_options_t options = {
        .hint=hint, .threads=workers,
        .interrupt=stop ? stop_requested : NULL, .interrupt_arg=&request
    };
    mpz_array_t *f = alloc_mpz_array(8);
    uint32_array_t *m = alloc_uint32_array(8);
    const ecode_t code = tifa_factor(f, m, n, FIND_COMPLETE_FACTORIZATION, &options);
    int status = -1;
    if (code == COMPLETE_FACTORIZATION_FOUND && f->length == 2 && m->length == 2
        && m->data[0] == 1 && m->data[1] == 1 && proper_factor(n, f->data[0])) {
        mpz_get_str(out, 16, f->data[0]);
        status = 1;
    } else if (stop_requested(&request) || code == GIVING_UP || code == NO_FACTOR_FOUND) {
        status = 0;
    }
    free_uint32_array(m);
    free_mpz_array(f);
    mpz_clear(n);
    return status;
}

int race_qs(const char *hex, char *out, stop_function stop, void *arg) {
    return complete(hex, out, TIFA_FACTOR_BALANCED, 1, stop, arg);
}

int race_ecm(const char *hex, char *out, stop_function stop, void *arg) {
    if (!out) return -1;
    out[0] = '\0';
    stop_request request = {stop, arg};
    if (stop_requested(&request)) return 0;
    mpz_t n, f;
    mpz_inits(n, f, NULL);
    int status = -1;
    const tifa_options_t options = {
        .threads=1, .interrupt=stop ? stop_requested : NULL, .interrupt_arg=&request
    };
    tifa_call_t call;
    if (parse_hex(n, hex) && mpz_odd_p(n) && tifa_call_begin(&call, &options)) {
        if (!race_native_prepass(f, n)) {
            status = 0;
        } else if (proper_factor(n, f)) {
            mpz_get_str(out, 16, f);
            status = 1;
        }
        tifa_call_end(&call);
    }
    mpz_clears(n, f, NULL);
    return status;
}

int race_general(const char *hex, char *out) {
    return complete(hex, out, TIFA_FACTOR_RANDOM, 1, NULL, NULL);
}

int race_long(const char *hex, char *out) {
    return complete(hex, out, TIFA_FACTOR_UNBALANCED, 1, NULL, NULL);
}

int race_long_workers(const char *hex, char *out, unsigned workers) {
    return complete(hex, out, TIFA_FACTOR_UNBALANCED, workers, NULL, NULL);
}

int race_qs_workers(const char *hex, char *out, unsigned workers) {
    return complete(hex, out, TIFA_FACTOR_BALANCED, workers, NULL, NULL);
}

int race_general_workers(const char *hex, char *out, unsigned workers) {
    return complete(hex, out, TIFA_FACTOR_RANDOM, workers, NULL, NULL);
}

/* Return 1 only when f and n/f are distinct proven primes. */
int race_verify(const char *hex, const char *factor, char *complement) {
    if (!complement) return 0;
    complement[0] = '\0';
    mpz_t n, f, q;
    mpz_inits(n, f, q, NULL);
    int ok = parse_hex(n, hex) && parse_hex(f, factor) && proper_factor(n, f);
    if (ok) {
        mpz_divexact(q, n, f);
        fmpz_t pf, pq;
        fmpz_init(pf);
        fmpz_init(pq);
        fmpz_set_mpz(pf, f);
        fmpz_set_mpz(pq, q);
        ok = mpz_cmp(q, f) != 0 && fmpz_is_prime(pf) && fmpz_is_prime(pq);
        fmpz_clear(pf);
        fmpz_clear(pq);
        if (ok) mpz_get_str(complement, 16, q);
    }
    mpz_clears(n, f, q, NULL);
    return ok;
}

uint64_t race_cpu_ns(void) {
    struct timespec value;
    return clock_gettime(CLOCK_PROCESS_CPUTIME_ID, &value) == 0
        ? UINT64_C(1000000000) * (uint64_t)value.tv_sec + (uint64_t)value.tv_nsec : 0;
}
