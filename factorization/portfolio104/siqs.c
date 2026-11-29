#include "../batch104/experiment.h"
#include "cofactorize.h"

/* The upstream RNG and this scratch space are single-threaded. Returned
   Word values are copied before any caller recurses. */
void asal_siqs_reset_rng(void);
static tiny_qs_params *context;
static mpz_t input, candidates[3];

void siqs_init(void)
{
    if (context) return;
    context = init_tinysiqs();
    if (!context) abort();
    mpz_inits(input, candidates[0], candidates[1], candidates[2], NULL);
}

void siqs_clear(void)
{
    if (!context) return;
    (void)free_tinysiqs(context);
    context = NULL;
    mpz_clears(input, candidates[0], candidates[1], candidates[2], NULL);
}

/* The caller has proved n composite and excluded all primes <=65521.
   A miss returns zero. Every proposed part still needs certification. */
unsigned siqs_parts(Word n, Word parts[PRIME_SLOTS])
{
    if (!context || !n || (n >> 104)) abort();
    if (!(n & 1) || n < (Word)65537 * 65537) return 0;
    word_to_mpz(input, n);
    if (mpz_perfect_power_p(input)) {
        /* Every base is at least 65537, so the exponent is at most six.
           mpz_root returns true only on exact roots. */
        for (unsigned e = 6; e >= 2; --e) {
            if (!mpz_root(candidates[0], input, e)) continue;
            Word root = word_from_mpz(candidates[0]);
            for (unsigned i = 0; i < e; ++i) parts[i] = root;
            return e;
        }
        return 0;
    }
    /* The upstream sieve targets 50--120 bits. Smaller rough residuals
       can use the caller's word backend. */
    if (n < ((Word)1 << 49)) return 0;
    asal_siqs_reset_rng();
    unsigned found = tinysiqs(context, input, candidates[0], candidates[1], candidates[2], 0);
    if (found == 0 || found > 3) return 0;
    Word rest = n;
    for (unsigned i = 0; i < found; ++i) {
        if (mpz_cmp_ui(candidates[i], 1) <= 0 || mpz_cmp(candidates[i], input) >= 0)
            return 0;
        Word part = word_from_mpz(candidates[i]);
        if (rest % part) return 0;
        parts[i] = part;
        rest /= part;
    }
    /* Upstream may stop after three finds with a composite remainder. */
    if (rest > 1) parts[found++] = rest;
    return found >= 2 ? found : 0;
}
