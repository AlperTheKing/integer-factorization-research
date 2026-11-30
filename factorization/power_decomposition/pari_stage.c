#include <pari/pari.h>
#include <stdlib.h>
#include <string.h>
#include "driver.h"

/* The pinned PARI and GMP builds use matching, nail-free native words. */
_Static_assert(GMP_NAIL_BITS == 0 && sizeof(mp_limb_t) == sizeof(ulong),
               "PARI and GMP word sizes must match");

void pp_pari_init(void)
{
    pari_init(16UL << 20, 500000);
    if (strcmp(PARI_MT_ENGINE, "single") || mt_nbthreads() != 1 ||
        factor_add_primes || factor_proven) {
        fprintf(stderr, "unexpected PARI configuration\n");
        exit(2);
    }
}

static GEN from_positive_mpz(mpz_srcptr n)
{
    long size = mpz_size(n);
    GEN value = cgetipos(size + 2);
    for (long i = 0; i < size; ++i)
        *int_W(value, i) = (long)mpz_getlimbn(n, i);
    return value;
}

static void to_positive_mpz(mpz_ptr dest, GEN value)
{
    if (typ(value) != t_INT || signe(value) <= 0) {
        fprintf(stderr, "invalid positive PARI integer\n");
        exit(2);
    }
    long limbs = lgefint(value) - 2;
    mp_limb_t *dst = mpz_limbs_write(dest, limbs);
    for (long i = 0; i < limbs; ++i)
        dst[i] = (mp_limb_t)*int_W(value, i);
    mpz_limbs_finish(dest, limbs);
}

long pp_pari(mpz_ptr base, mpz_srcptr n)
{
    if (mpz_cmp_ui(n, 1) == 0) {
        mpz_set_ui(base, 1);
        return 1;
    }
    pari_sp mark = avma;
    GEN root = NULL;
    long exponent = Z_isanypower(from_positive_mpz(n), &root);
    if (exponent > 1)
        to_positive_mpz(base, root);
    else {
        mpz_set(base, n);
        exponent = 1;
    }
    avma = mark;
    return exponent;
}

long pp_pari_factor(struct entry **items, mpz_srcptr n)
{
    pari_sp mark = avma;
    GEN factors = factorint(from_positive_mpz(n), 0);
    if (typ(factors) != t_MAT || lg(factors) != 3 ||
        lg(gel(factors, 1)) != lg(gel(factors, 2))) return -1;
    long len = lg(gel(factors, 1)) - 1;
    *items = len ? calloc((size_t)len, sizeof(**items)) : NULL;
    if (len && !*items) return -1;
    for (long i = 0; i < len; ++i) {
        mpz_init((*items)[i].p);
        to_positive_mpz((*items)[i].p, gcoeff(factors, i+1, 1));
        GEN exp = gcoeff(factors, i+1, 2);
        if (typ(exp) != t_INT || signe(exp) <= 0 || lgefint(exp) > 3 ||
            mpz_cmp_ui((*items)[i].p, 2) < 0) return -1;
        (*items)[i].e = itou(exp);
    }
    avma = mark;
    return len;
}

void pp_pari_clear(void)
{
    pari_close();
}
