/* Independent single-threaded probable-prime controls for the reported cofactor. */
#include <gmp.h>
#include <openssl/bn.h>
#include <openssl/crypto.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

static BN_CTX *context;

int reuse_openssl_init(void) {
    if (OPENSSL_version_major()!=3 || OPENSSL_version_minor()!=5 || OPENSSL_version_patch()!=9)
        return 0;
    context=BN_CTX_new();
    return context!=NULL;
}

int reuse_openssl(mpz_srcptr n) {
    size_t bytes=(mpz_sizeinbase(n,2)+7)/8;
    unsigned char *raw=malloc(bytes);
    if (!raw) abort();
    size_t written=0;
    mpz_export(raw,&written,1,1,1,0,n);
    BN_CTX_start(context);
    BIGNUM *v=BN_CTX_get(context);
    if (!v || !BN_bin2bn(raw,(int)written,v)) abort();
    free(raw);
    int answer=BN_check_prime(v,context,NULL);
    BN_CTX_end(context);
    if (answer!=0 && answer!=1) { fprintf(stderr,"BN_check_prime failed\n"); abort(); }
    return answer ? 2 : 0;
}

/* Given 5 <= n odd, draw uniformly in [2,n-2]. Compare candidate with the
 * exact upper limit before adding two, avoiding all modular-reduction bias. */
static void draw_base(mpz_ptr a,mpz_srcptr range,unsigned char *raw,size_t len,unsigned mask) {
    do {
        arc4random_buf(raw,len);
        raw[0]&=(unsigned char)mask;
        mpz_import(a,len,1,1,1,0,raw);
    } while (mpz_cmp(a,range)>=0);
    mpz_add_ui(a,a,2);
}

int reuse_gmp_mr(mpz_srcptr n) {
    if (mpz_cmp_ui(n,2)<0) return 0;
    if (mpz_cmp_ui(n,3)<=0) return 1;
    if (mpz_even_p(n)) return 0;

    mpz_t minus,range,d,a,x;
    mpz_inits(minus,range,d,a,x,NULL);
    mpz_sub_ui(minus,n,1);
    mpz_sub_ui(range,n,3);
    mp_bitcnt_t shifts=mpz_scan1(minus,0);
    mpz_fdiv_q_2exp(d,minus,shifts);
    size_t bits=mpz_sizeinbase(range,2), bytes=(bits+7)/8;
    unsigned mask=0xffu>>(8*bytes-bits);
    unsigned char *raw=malloc(bytes);
    if (!raw) abort();
    int answer=2;
    for (unsigned i=0;i<64;i++) {
        draw_base(a,range,raw,bytes,mask);
        mpz_powm(x,a,d,n);
        if (mpz_cmp_ui(x,1)==0 || mpz_cmp(x,minus)==0) continue;
        mp_bitcnt_t j=1;
        for (;j<shifts;j++) {
            mpz_mul(x,x,x);
            mpz_mod(x,x,n);
            if (mpz_cmp(x,minus)==0) break;
        }
        if (j==shifts) { answer=0; break; }
    }
    free(raw);
    mpz_clears(minus,range,d,a,x,NULL);
    return answer;
}
