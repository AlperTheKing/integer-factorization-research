#define _POSIX_C_SOURCE 200809L
#include <dlfcn.h>
#include <gmp.h>
#include <flint/flint.h>
#include <flint/fmpz.h>
#include <flint/fmpz_factor.h>
#include <flint/qsieve.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

enum backend { TIFA, MSIQS, FLINT_FULL, FLINT_QS, PARI_FULL };
typedef int (*factor_fn)(mpz_srcptr, mpz_ptr, mpz_ptr, unsigned);
typedef int (*verdict_fn)(mpz_srcptr);
static factor_fn provider;
static verdict_fn decide;
static unsigned kind, api_threads;
extern int wide_pari_init(void);
extern int wide_pari_factor(mpz_srcptr, mpz_ptr, mpz_ptr);

static void *load_symbol(const char *path, const char *name) {
    void *lib = dlopen(path, RTLD_NOW | RTLD_LOCAL);
    void *fn = lib ? dlsym(lib, name) : NULL;
    if (!fn) fprintf(stderr, "%s %s: %s\n", path, name, dlerror());
    return fn;
}

int wide_prepare(unsigned engine, unsigned cap, const char *lib, const char *a4) {
    if (engine > PARI_FULL || (cap != 1 && cap != 2) || (engine == PARI_FULL && cap != 1)) return 0;
    kind = engine;
    api_threads = kind == MSIQS ? 1 : cap;
    flint_set_num_threads((kind == FLINT_FULL || kind == FLINT_QS) ? cap : 1);
    decide = (verdict_fn)load_symbol(a4, "a4pair_mpz");
    if (!decide) return 0;
    if (kind == PARI_FULL) return wide_pari_init();
    if (kind != TIFA && kind != MSIQS) return 1;
    provider = (factor_fn)load_symbol(lib, "parallel_factor");
    return provider != NULL;
}

static int flint_pair(mpz_srcptr n, mpz_ptr p, mpz_ptr q) {
    /* Direct QS requires a known composite other than a perfect power. */
    if (kind == FLINT_QS && (mpz_perfect_power_p(n) || mpz_probab_prime_p(n, 25))) return 0;
    fmpz_t input;
    fmpz_init(input);
    fmpz_set_mpz(input, n);
    fmpz_factor_t f;
    fmpz_factor_init(f);
    if (kind == FLINT_QS) qsieve_factor(f, input);
    else fmpz_factor(f, input);
    int ok = f->num == 2 && f->exp[0] == 1 && f->exp[1] == 1;
    if (ok) {
        fmpz_get_mpz(p, f->p);
        fmpz_get_mpz(q, f->p + 1);
    }
    fmpz_factor_clear(f);
    fmpz_clear(input);
    return ok;
}

int wide_solve(const char *hex, char *phex, char *qhex, int *pv, int *qv) {
    mpz_t n, p, q, product;
    mpz_inits(n, p, q, product, NULL);
    int status = -1;
    if (mpz_set_str(n, hex, 16) != 0 || mpz_even_p(n) || mpz_sgn(n) <= 0) goto done;
    size_t bits = mpz_sizeinbase(n, 2);
    if (bits < 132 || bits > 192) goto done;
    int found;
    if (kind == FLINT_FULL || kind == FLINT_QS) found = flint_pair(n, p, q);
    else if (kind == PARI_FULL) found = wide_pari_factor(n, p, q);
    else found = provider(n, p, q, api_threads);
    status = 0;
    if (found != 1) goto done;
    if (mpz_cmp(p, q) > 0) mpz_swap(p, q);
    status = -2;
    if (mpz_cmp_ui(p, 1) <= 0 || mpz_cmp(p, q) == 0 || mpz_cmp(q, n) >= 0) goto done;
    mpz_mul(product, p, q);
    if (mpz_cmp(product, n) != 0) goto done;
    *pv = decide(p);
    *qv = decide(q);
    status = -3;
    if ((*pv != 1 && *pv != 2) || (*qv != 1 && *qv != 2)) goto done;
    mpz_get_str(phex, 16, p);
    mpz_get_str(qhex, 16, q);
    status = 1;
done:
    mpz_clears(n, p, q, product, NULL);
    return status;
}

uint64_t wide_cpu_ns(void) {
    struct timespec ts;
    if (clock_gettime(CLOCK_PROCESS_CPUTIME_ID, &ts)) abort();
    return UINT64_C(1000000000)*(uint64_t)ts.tv_sec + (uint64_t)ts.tv_nsec;
}
