/* Resident macOS comparison on individual products of two distinct primes. */
#define _POSIX_C_SOURCE 200809L
#include <gmp.h>
#include <stdint.h>

#if defined(TIFA) || defined(MAINLINE)

#if defined(TIFA)
#include <tifa_factor.h>
#include <tuning.h>
#else
#include "siqs.h"
#endif

int parallel_factor(const mpz_t n, mpz_t p, mpz_t q, unsigned api_threads)
{
#if defined(TIFA)
    /* The published 72–104-bit grid ends at 104; use actual factory
     * parameters from 105 bits, including the usual extrapolation margin. */
    static int previous_grid = -1;
    size_t bits = mpz_sizeinbase(n,2);
    int use_grid = bits >= 72 && bits <= 104;
    if (previous_grid != use_grid) {
        tifa_tuning_set_dir(use_grid ? NULL : "");
        previous_grid = use_grid;
    }
    mpz_array_t *f = alloc_mpz_array(8);
    uint32_array_t *mult = alloc_uint32_array(8);
    tifa_options_t options = {.threads=api_threads, .hint=TIFA_FACTOR_RANDOM};
    ecode_t code = tifa_factor(f, mult, n, FIND_COMPLETE_FACTORIZATION, &options);
    int ok = code == COMPLETE_FACTORIZATION_FOUND && f->length == 2 &&
             mult->length == 2 && mult->data[0] == 1 && mult->data[1] == 1;
    if (ok) {
        mpz_set(p, f->data[0]);
        mpz_set(q, f->data[1]);
    }
    free_mpz_array(f);
    free_uint32_array(mult);
#else
    uint32_t count = 0;
    mpz_t *f = gmp_siqs(n, &count, 0, 0, api_threads, 0);
    int ok = count == 2;
    if (ok) {
        mpz_set(p, f[0]);
        mpz_set(q, f[1]);
    }
    gmp_siqs_free(f, count);
#endif
    return ok;
}

#else
#include <dlfcn.h>
#include <flint/fmpz.h>
#include <flint/fmpz_factor.h>
#include <inttypes.h>
#include <limits.h>
#include <mach/mach_time.h>
#include <mach-o/dyld.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

typedef int (*factor_fn)(const mpz_t, mpz_t, mpz_t, unsigned);

static int valid(const mpz_t n, const mpz_t p, const mpz_t q)
{
    if (mpz_cmp_ui(p,2) < 0 || mpz_cmp_ui(q,2) < 0 || mpz_cmp(p,q) == 0)
        return 0;
    mpz_t prod;
    fmpz_t z;
    mpz_init(prod);
    fmpz_init(z);
    mpz_mul(prod,p,q);
    fmpz_set_mpz(z,p);
    int ok = mpz_cmp(n,prod) == 0 && fmpz_is_prime(z);
    if (ok) {
        fmpz_set_mpz(z,q);
        ok = fmpz_is_prime(z);
    }
    fmpz_clear(z);
    mpz_clear(prod);
    return ok;
}

static int flint_factor_pair(const mpz_t n, mpz_t p, mpz_t q)
{
    fmpz_t input;
    fmpz_factor_t factors;
    fmpz_init(input);
    fmpz_set_mpz(input,n);
    fmpz_factor_init(factors);
    fmpz_factor(factors,input);
    int ok = factors->num == 2 && factors->exp[0] == 1 && factors->exp[1] == 1;
    if (ok) {
        fmpz_get_mpz(p,factors->p);
        fmpz_get_mpz(q,factors->p+1);
    }
    fmpz_factor_clear(factors);
    fmpz_clear(input);
    return ok;
}

static uint64_t cpu_time(void)
{
    struct timespec s;
    if (clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&s)) abort();
    return UINT64_C(1000000000) * s.tv_sec + s.tv_nsec;
}

int main(int argc, char **argv)
{
    if (argc != 2) return 2;
    const int tifa = !strcmp(argv[1],"stock") || !strcmp(argv[1],"retained");
    const int is_flint = !strcmp(argv[1],"flint");
    const int generous = !strcmp(argv[1],"msiqs2plus");
    const int msiqs = !strcmp(argv[1],"msiqs") || generous;
    if (!tifa && !is_flint && !msiqs) return 2;
    void *handle = NULL;
    factor_fn solve = NULL;
    if (!is_flint) {
        char exe[PATH_MAX], lib[PATH_MAX], resolved[PATH_MAX];
        uint32_t path_len = sizeof(exe);
        if (_NSGetExecutablePath(exe,&path_len) || !realpath(exe,resolved)) return 2;
        char *end = strrchr(resolved,'/');
        if (!end) return 2;
        *end = 0;
        if (snprintf(lib,sizeof(lib),"%s/%s.dylib",resolved,msiqs ? "msiqs" : argv[1])
            >= (int)sizeof(lib)) return 2;
        handle = dlopen(lib,RTLD_LOCAL|RTLD_NOW);
        if (!handle) { fprintf(stderr,"%s\n",dlerror()); return 2; }
        solve = (factor_fn)dlsym(handle,"parallel_factor");
        if (!solve) return 2;
        if (tifa) {
            if (snprintf(lib,sizeof(lib),"%s/grid",resolved) >= (int)sizeof(lib) ||
                setenv("TIFA_TUNING_DIR",lib,1)) return 2;
        }
    }
    flint_set_num_threads(1);
    mach_timebase_info_data_t scale;
    if (mach_timebase_info(&scale) || !scale.denom) return 2;

    mpz_t n,p,q;
    mpz_inits(n,p,q,NULL);
    unsigned cap;
    char line[256], hex[200], extra;
    while (fgets(line,sizeof(line),stdin)) {
        if (sscanf(line,"%u %199s %c",&cap,hex,&extra) != 2 || !cap || cap > 64 ||
            mpz_set_str(n,hex,16) || mpz_cmp_ui(n,2) <= 0) return 2;
        /* TIFA's caller collects; parallel msiqs has a separate coordinator.
         * msiqs(1) is the serial implementation, even at a total cap of two. */
        if (generous && cap != 2) return 2;
        unsigned api_threads = msiqs && cap > 1 && !generous ? cap-1 : cap;
        uint64_t cpu = cpu_time();
        uint64_t wall = mach_absolute_time();
        int ok;
        if (is_flint) {
            if (flint_get_num_threads() != (int)cap) flint_set_num_threads((int)cap);
            ok = flint_factor_pair(n,p,q);
        } else {
            ok = solve(n,p,q,api_threads);
        }
        ok = ok && valid(n,p,q);
        int fallback = !is_flint && !ok;
        if (fallback) ok = flint_factor_pair(n,p,q) && valid(n,p,q);
        if (!ok) {
            fprintf(stderr,"expected a product of two distinct primes\n");
            return 2;
        }
        if (mpz_cmp(p,q) > 0) mpz_swap(p,q);
        wall = (uint64_t)((__uint128_t)(mach_absolute_time()-wall)*scale.numer/scale.denom);
        cpu = cpu_time()-cpu;
        gmp_printf("%u\t%Zx\t%Zx\t%Zx\t%" PRIu64 "\t%" PRIu64 "\t%d\t%u\n",
                   cap,n,p,q,wall,cpu,fallback,api_threads);
        fflush(stdout);
    }
    mpz_clears(n,p,q,NULL);
    if (handle) dlclose(handle);
    return ferror(stdin) || ferror(stdout) ? 2 : 0;
}
#endif
