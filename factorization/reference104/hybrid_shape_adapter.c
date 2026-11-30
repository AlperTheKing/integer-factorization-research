#include <gmp.h>
#include <stdint.h>
#include <stdlib.h>

#if defined(PARI_ENGINE)
#include <pari/pari.h>
#include <string.h>

void shape_init(void) {
    pari_init(16UL << 20, 500000);
    if (PARI_VERSION_CODE != PARI_VERSION(2,19,1) || strcmp(PARI_MT_ENGINE,"single") ||
        mt_nbthreads() != 1 || factor_add_primes || factor_proven) abort();
}

static void copy_gen(mpz_t out, GEN value) {
    if (signe(value) <= 0 || expi(value) >= 128) abort();
    mpz_set_ui(out, itou(shifti(value, -64)));
    mpz_mul_2exp(out, out, 64);
    mpz_add_ui(out, out, mod2BIL(value));
}

int range_factor(const mpz_t n, mpz_t p, mpz_t q) {
    if (mpz_sizeinbase(n,2) > 128) abort();
    pari_sp mark = avma;
    GEN answer = factorint(uutoi(mpz_getlimbn(n,1),mpz_getlimbn(n,0)),0);
    int ok = typ(answer)==t_MAT && lg(answer)==3 && lg(gel(answer,1))==3 &&
        lg(gel(answer,2))==3 && equali1(gcoeff(answer,1,2)) && equali1(gcoeff(answer,2,2));
    if (ok) {
        copy_gen(p,gcoeff(answer,1,1));
        copy_gen(q,gcoeff(answer,2,1));
    }
    set_avma(mark);
    return ok;
}
#elif defined(FLINT_ENGINE)
#include <flint/fmpz.h>
#include <flint/fmpz_factor.h>

int range_factor(const mpz_t n, mpz_t p, mpz_t q) {
    fmpz_t in;
    fmpz_factor_t factors;
    fmpz_init(in);
    fmpz_factor_init(factors);
    fmpz_set_mpz(in,n);
    fmpz_factor(factors,in);
    int ok=factors->num==2 && factors->exp[0]==1 && factors->exp[1]==1;
    if (ok) {
        fmpz_get_mpz(p,factors->p);
        fmpz_get_mpz(q,factors->p+1);
    }
    fmpz_factor_clear(factors);
    fmpz_clear(in);
    return ok;
}
#endif
