#include <gmp.h>
#include <pari/pari.h>
#include <string.h>

/* PARI and GMP here are compiled for the same 64-bit, nail-free limb ABI. */
_Static_assert(GMP_NUMB_BITS==64 && sizeof(ulong)==8, "requires 64-bit limbs");

int wide_pari_start(void) {
    pari_init(64UL << 20,500000);
    return !strcmp(PARI_MT_ENGINE,"single") && mt_nbthreads()==1;
}

int wide_pari_prime(mpz_srcptr n) {
    pari_sp mark=avma;
    long len=(long)mpz_size(n);
    GEN v=cgetipos(len+2);
    for (long i=0;i<len;i++) *int_W(v,i)=(long)mpz_getlimbn(n,i);
    int r=isprime(v);
    avma=mark;
    return r;
}
