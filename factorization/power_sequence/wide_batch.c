/* Preserve a composite gcd when it is a proper divisor of the input. */
#include <dlfcn.h>
#include <gmp.h>
#include <pthread.h>
#include <stdlib.h>

#ifndef WIDE_TRIAL_BITS
#define WIDE_TRIAL_BITS 28
#endif
_Static_assert(WIDE_TRIAL_BITS >= 16 && WIDE_TRIAL_BITS <= 28, "unsupported batch limit");
typedef int (*probe_fn)(mpz_ptr, mpz_srcptr, unsigned);
typedef int (*init_fn)(unsigned);
static probe_fn brent;
static pthread_once_t small_once = PTHREAD_ONCE_INIT;
static pthread_once_t wide_once = PTHREAD_ONCE_INIT;
static mpz_t small_product, wide_product;
static size_t small_bytes, wide_bytes;

static void init_small(void)
{
    const char *path = getenv("SEQUENCE_BRENT_LIB");
    if (!path) path = WIDE_CLASSICAL_DEFAULT;
    void *handle = dlopen(path, RTLD_NOW | RTLD_LOCAL);
    if (!handle) return;
    init_fn init = (init_fn)dlsym(handle, "pp_hidden_init_mode");
    probe_fn stock = (probe_fn)dlsym(handle, "pp_hidden");
    if (!init || !stock || init(0) != 1) {
        dlclose(handle);
        return;
    }
    mpz_init(small_product);
    mpz_primorial_ui(small_product, (1UL << 16) - 1);
    small_bytes = mpz_size(small_product) * sizeof(mp_limb_t);
    brent = stock;
}

static void init_wide(void)
{
    mpz_init(wide_product);
    mpz_primorial_ui(wide_product, (1UL << WIDE_TRIAL_BITS) - 1);
    wide_bytes = mpz_size(wide_product) * sizeof(mp_limb_t);
}

int pp_hidden_init_mode(unsigned mode)
{
    if (mode == 0) return pthread_once(&small_once, init_small) == 0 && brent ? 1 : -1;
    if (mode == 1) return pthread_once(&wide_once, init_wide) == 0 ? 1 : -1;
    return -1;
}

/* Each measured process initializes and uses exactly one mode. */
size_t pp_trial_storage(void) { return small_bytes + wide_bytes; }
unsigned long pp_trial_limit(void) { return (1UL << WIDE_TRIAL_BITS) - 1; }

int pp_hidden(mpz_ptr out, mpz_srcptr n, unsigned mode)
{
    if (!out || !n || mode > 1) return -1;
    if (mpz_cmp_ui(n, 3) <= 0) return 0;
    if (pp_hidden_init_mode(mode) != 1) return -1;
    mpz_t g;
    mpz_init(g);
    mpz_gcd(g, n, mode == 0 ? small_product : wide_product);
    int found = mpz_cmp_ui(g, 1) > 0 && mpz_cmp(g, n) < 0;
    if (found) mpz_set(out, g);
    mpz_clear(g);
    return !found && mode == 0 ? brent(out, n, 0) : found;
}
