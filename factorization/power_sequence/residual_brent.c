/* Exact power checks after a second call to the pinned stock FLINT Brent probe. */
#include <dlfcn.h>
#include <gmp.h>
#include <pthread.h>
#include <stdlib.h>

typedef int (*probe_init_fn)(unsigned);
typedef int (*probe_fn)(mpz_ptr, mpz_srcptr, unsigned);

static pthread_once_t init_once = PTHREAD_ONCE_INIT;
static probe_fn brent;
static const unsigned long max_multiplier = (1UL << 28) - 1;

static void load_probe(void)
{
    const char *path = getenv("SEQUENCE_BRENT_LIB");
    if (!path) path = RESIDUAL_CLASSICAL_DEFAULT;
    void *provider = dlopen(path, RTLD_NOW | RTLD_LOCAL);
    if (!provider) return;
    probe_init_fn init = (probe_init_fn)dlsym(provider, "pp_hidden_init_mode");
    probe_fn probe = (probe_fn)dlsym(provider, "pp_hidden");
    if (!init || !probe || init(0) != 1) {
        dlclose(provider);
        return;
    }
    brent = probe; /* Keep its provider resident for the process lifetime. */
}

int pp_refine_init(void)
{
    if (pthread_once(&init_once, load_probe) != 0) return -1;
    return brent ? 1 : -1;
}

static int certifies(mpz_srcptr c, mpz_srcptr d, mpz_srcptr r,
                     mp_bitcnt_t m, mpz_ptr quotient, mpz_ptr root)
{
    if (mpz_cmp_ui(c, 2) < 0 || mpz_cmp_ui(c, max_multiplier) > 0 ||
        mpz_cmp(c, d) == 0 || !mpz_divisible_p(r, c)) return 0;
    mpz_divexact(quotient, r, c);
    return mpz_root(root, quotient, m) != 0;
}

int pp_refine(mpz_ptr out, mpz_srcptr n, mpz_srcptr d)
{
    if (!out || !n || !d || mpz_cmp_ui(d, 1) <= 0 || mpz_cmp(n, d) <= 0)
        return 0;
    mpz_t r;
    mpz_init(r);
    mp_bitcnt_t m = mpz_remove(r, n, d);
    int found = 0;
    if (m >= 2 && mpz_cmp_ui(r, 1) > 0) {
        if (mpz_cmp_ui(r, max_multiplier) <= 0) {
            /* n / r is d^m. Maximality of m implies r != d. */
            mpz_set(out, r);
            found = 1;
        } else if (m <= 128) {
            if (pp_refine_init() != 1) {
                mpz_clear(r);
                return -1;
            }
            mpz_t q, cofactor, quotient, root;
            mpz_inits(q, cofactor, quotient, root, NULL);
            int verdict = brent(q, r, 0);
            if (verdict == 1 && mpz_cmp_ui(q, 1) > 0 &&
                mpz_cmp(q, r) < 0 && mpz_divisible_p(r, q)) {
                if (certifies(q, d, r, m, quotient, root)) {
                    mpz_set(out, q);
                    found = 1;
                } else {
                    mpz_remove(cofactor, r, q);
                    if (certifies(cofactor, d, r, m, quotient, root)) {
                        mpz_set(out, cofactor);
                        found = 1;
                    }
                }
            }
            mpz_clears(q, cofactor, quotient, root, NULL);
        }
    }
    mpz_clear(r);
    return found;
}
