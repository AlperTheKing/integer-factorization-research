/* Keep the frozen factor providers and the original four guarded methods. */
#define solver_init original_solver_init
#define solver_prime original_solver_prime
#include "solver_native.c"
#undef solver_init
#undef solver_prime

extern int reuse_openssl_init(void);
extern int reuse_openssl(mpz_srcptr);
extern int reuse_gmp_mr(mpz_srcptr);

void solver_init(int proof,const char *library,const char *a4_library) {
    int original=proof;
    if (proof==11) original=9;       /* SQFT3 */
    if (proof==12) original=8;       /* Miller–Rabin on the common arithmetic */
    original_solver_init(original,library,a4_library);
    if (proof==14 && !reuse_openssl_init()) abort();
}

int solver_prime(int proof,uint64_t hi,uint64_t lo) {
    if (proof!=13 && proof!=14) return original_solver_prime(proof,hi,lo);
    uint64_t words[2]={lo,hi};
    mpz_t x;
    mpz_init(x);
    mpz_import(x,hi?2:1,-1,sizeof(*words),0,0,words);
    int verdict=proof==13 ? reuse_gmp_mr(x) : reuse_openssl(x);
    mpz_clear(x);
    switch (verdict) {
        case 0: return 0;
        case 1: case 2: return 1;
        default: fprintf(stderr,"invalid guarded verifier verdict %d\n",verdict); abort();
    }
}
