#include <gmp.h>
#include <pari/pari.h>
#include <string.h>

#ifdef ENABLE_TLS
#error "requires the single-engine PARI build pinned by pairproof"
#endif
_Static_assert(GMP_NUMB_BITS == 64 && sizeof(ulong) == 8, "requires 64-bit nail-free limbs");

int wide_pari_init(void) {
    pari_init(64UL << 20, 500000);
    return !strcmp(PARI_MT_ENGINE, "single") && mt_nbthreads() == 1 &&
           !factor_proven && !factor_add_primes;
}

/* PARI's int_W accessor indexes by significance on both kernel limb orders. */
static int to_mpz(mpz_ptr dst, GEN value) {
    if (typ(value) != t_INT || signe(value) <= 0) return 0;
    mpz_set_ui(dst, 0);
    for (long i = lgefint(value) - 2; i > 0; --i) {
        mpz_mul_2exp(dst, dst, 64);
        mpz_add_ui(dst, dst, (ulong)*int_W(value, i-1));
    }
    return 1;
}

int wide_pari_factor(mpz_srcptr n, mpz_ptr p, mpz_ptr q) {
    pari_sp mark = avma;
    long count = (long)mpz_size(n);
    GEN x = cgetipos(count + 2);
    for (long i = 0; i < count; ++i) *int_W(x,i) = (long)mpz_getlimbn(n,i);
    GEN f = factorint(x, 0);
    int ok = typ(f) == t_MAT && lg(f) == 3 && lg(gel(f,1)) == 3 && lg(gel(f,2)) == 3 &&
             equali1(gcoeff(f,1,2)) && equali1(gcoeff(f,2,2)) &&
             to_mpz(p, gcoeff(f,1,1)) && to_mpz(q, gcoeff(f,2,1));
    avma = mark;
    return ok;
}
