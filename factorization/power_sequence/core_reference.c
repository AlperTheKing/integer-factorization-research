/* Scalar PARI core(n), using the instance already initialized by the driver. */
#include <gmp.h>
#include <pari/pari.h>
#include <limits.h>
#include <string.h>

_Static_assert(GMP_NAIL_BITS == 0 && sizeof(mp_limb_t) == sizeof(ulong),
               "native GMP and PARI integer words must match");

int pp_hidden_init_mode(unsigned mode)
{
    return mode == 0 && pari_mainstack && avma &&
           strcmp(PARI_MT_ENGINE, "single") == 0 && mt_nbthreads() == 1 &&
           !factor_add_primes && !factor_proven ? 1 : -1;
}

static GEN from_mpz(mpz_srcptr n)
{
    long size = (long)mpz_size(n);
    GEN x = cgetipos(size + 2);
    for (long i = 0; i < size; i++)
        *int_W(x, i) = (long)mpz_getlimbn(n, i);
    return x;
}

static void to_mpz(mpz_ptr out, GEN x)
{
    long size = lgefint(x) - 2;
    mp_limb_t *words = mpz_limbs_write(out, size);
    for (long i = 0; i < size; i++)
        words[i] = (mp_limb_t)*int_W(x, i);
    mpz_limbs_finish(out, size);
}

static int split(mpz_ptr out, mpz_srcptr n)
{
    GEN x = from_mpz(n);
    GEN u = core(x);
    if (typ(u) != t_INT || signe(u) <= 0 || cmpii(u, x) > 0)
        return -1;
    if (equalii(u, x))
        return 0; /* Squarefree: every prime exponent is one. */
    GEN divisor;
    if (equali1(u)) {
        divisor = sqrtint(x);
    } else {
        GEN t = diviiexact(x, u);
        GEN repeated_odd = gcdii(u, t);
        GEN single = diviiexact(u, repeated_odd);
        divisor = equali1(single) ? u : single;
    }
    if (equali1(divisor) || cmpii(divisor, x) >= 0)
        return 0;
    to_mpz(out, divisor);
    return 1;
}

int pp_hidden(mpz_ptr out, mpz_srcptr n, unsigned mode)
{
    if (!out || !n || mode != 0 || mpz_sgn(n) <= 0 || !pari_mainstack || !avma)
        return -1;
    if (mpz_cmp_ui(n, 1) == 0)
        return 0;
    if (mpz_size(n) > LONG_MAX - 2)
        return -1;
    pari_sp mark = avma;
    volatile int result = -1;
    pari_CATCH(CATCH_ALL) {
        result = -1;
    } pari_TRY {
        result = split(out, n);
    } pari_ENDCATCH;
    set_avma(mark);
    return result;
}
