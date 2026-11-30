/* Stock FLINT probes behind the same decision and full-output driver. */
#include <stdlib.h>
#include <gmp.h>
#include <flint/fmpz.h>
#include <flint/fmpz_factor.h>

static unsigned long rotation_seed;

int pp_hidden_init_mode(unsigned mode)
{
    const char *seed = getenv("PROBE_ROTATION_SEED");
    rotation_seed = seed ? strtoul(seed, NULL, 10) : 317161;
    return mode < 2;
}

int pp_hidden(mpz_ptr out, mpz_srcptr input, unsigned mode)
{
    if (mode > 1 || mpz_cmp_ui(input, 3) <= 0) return 0;
    if (mpz_even_p(input)) {
        mpz_set_ui(out, 2);
        return 1;
    }
    fmpz_t n, d;
    fmpz_init(n);
    fmpz_init(d);
    fmpz_set_mpz(n, input);
    flint_rand_t rng;
    flint_rand_init(rng);
    flint_rand_set_seed(rng, rotation_seed, mpz_get_ui(input));
    int found;
    if (mode == 0)
        found = fmpz_factor_pollard_brent(d, rng, n, 2, 1024);
    else
        found = fmpz_factor_ecm(d, 4, 50, 500, rng, n);
    int proper = found && fmpz_cmp_ui(d, 1)>0 && fmpz_cmp(d, n)<0;
    if (proper) fmpz_get_mpz(out, d);
    flint_rand_clear(rng);
    fmpz_clear(d);
    fmpz_clear(n);
    return proper;
}
