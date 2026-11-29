/* Full prime/exponent outputs for positive single-word benchmark inputs. */
#include <stdint.h>
#include <stdlib.h>
#include <flint/ulong_extras.h>
#include <pari/pari.h>

_Static_assert(sizeof(ulong) >= sizeof(uint64_t), "64-bit word required");

void ref_init(void)
{
    flint_set_num_threads(1);
    pari_init(8UL << 20, 500000);
    sd_nbthreads("1", d_SILENT);
    if (mt_nbthreads() != 1 || flint_get_num_threads() != 1)
        abort();
}

void ref_clear(void)
{
    pari_close();
}

void ref_flint(uint64_t n, n_factor_t *out)
{
    n_factor(out, (ulong)n, 1);
}

void ref_pari(uint64_t n, n_factor_t *out)
{
    pari_sp mark = avma;
    GEN result = factoru((ulong)n);
    GEN primes = gel(result, 1), exponents = gel(result, 2);
    out->num = (int)(lg(primes) - 1);
    for (int i = 0; i < out->num; ++i) {
        out->p[i] = (ulong)primes[i + 1];
        out->exp[i] = (int)exponents[i + 1];
    }
    set_avma(mark);
}
