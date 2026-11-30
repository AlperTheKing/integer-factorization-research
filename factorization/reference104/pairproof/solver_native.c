#include <dlfcn.h>
#include <gmp.h>
#include <flint/flint.h>
#include <flint/fmpz.h>
#include <flint/fmpz_factor.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef int (*factor_fn)(const mpz_t, mpz_t, mpz_t, unsigned);
typedef int (*proof_fn)(uint64_t, uint64_t);
enum { STOCK, RETAINED, MSIQS, FLINT_FACTOR, PARI_FACTOR };
static factor_fn solvers[3];
static proof_fn external_proof;
static proof_fn a4_proof;
extern void solver_pari_start(void);
extern int solver_pari_prime(uint64_t hi, uint64_t lo);
extern int solver_pari_pair(uint64_t hi, uint64_t lo, char *p, char *q);

static void *symbol(const char *path, const char *name) {
    void *lib = dlopen(path, RTLD_LOCAL | RTLD_NOW);
    void *result = lib ? dlsym(lib, name) : NULL;
    if (!result) { fprintf(stderr, "%s: %s\n", path, dlerror()); exit(2); }
    return result;
}

void solver_init(int proof, const char *proof_path, const char *a4_path) {
    flint_set_num_threads(1);
    if (proof==1 || proof==4) solver_pari_start();
    if (proof==2 || proof==3 || proof==5 || proof==7)
        external_proof = (proof_fn)symbol(proof_path, (proof==2 || proof==7) ? "pairproof_prime" : "stockproof_prime");
    if (proof>=6 && proof<=10)
        a4_proof = (proof_fn)symbol(a4_path, proof==8 ? "mrpair_verdict" : proof==9 ? "sqftpair_verdict" : "a4pair_verdict");
}

void solver_prepare(unsigned engine, const char *directory) {
    if (engine == PARI_FACTOR) solver_pari_start();
    if (engine >= 3 || solvers[engine]) return;
    const char *names[] = {"stock", "retained", "msiqs"};
    char path[4096];
    if (snprintf(path, sizeof(path), "%s/%s.dylib", directory, names[engine]) >= (int)sizeof(path))
        abort();
    solvers[engine] = (factor_fn)symbol(path, "parallel_factor");
}

int solver_prime(int proof, uint64_t hi, uint64_t lo) {
    if (proof>=6 && proof<=9) {
        int result = a4_proof(hi,lo);
        switch (result) {
            case 0: return 0;
            case 1: return 1;
            case 2: return proof==7 ? external_proof(hi,lo) : 1;
            default: fprintf(stderr, "invalid A4/MR verdict %d\n",result); abort();
        }
    }
    if (proof==1) return solver_pari_prime(hi,lo);
    if (proof==2 || proof==3) return external_proof(hi,lo);
    fmpz_t z;
    fmpz_init(z);
    fmpz_set_uiui(z,hi,lo);
    int ok = fmpz_is_prime(z);
    fmpz_clear(z);
    return ok;
}

int solver_pair(unsigned engine, unsigned threads, uint64_t hi, uint64_t lo, char *p, char *q) {
    if (engine == PARI_FACTOR) return solver_pari_pair(hi, lo, p, q);
    mpz_t a, b, n;
    mpz_inits(a,b,n,NULL);
    int ok;
    if (engine == FLINT_FACTOR) {
        fmpz_t input;
        fmpz_init(input);
        fmpz_set_uiui(input,hi,lo);
        fmpz_factor_t f;
        fmpz_factor_init(f);
        fmpz_factor(f,input);
        ok = f->num==2 && f->exp[0]==1 && f->exp[1]==1;
        if (ok) { fmpz_get_mpz(a,f->p); fmpz_get_mpz(b,f->p+1); }
        fmpz_factor_clear(f);
        fmpz_clear(input);
    } else {
        const uint64_t limbs[] = {lo,hi};
        mpz_import(n,2,-1,sizeof(uint64_t),0,0,limbs);
        ok = solvers[engine](n,a,b,threads);
    }
    if (ok && mpz_sgn(a)>0 && mpz_sgn(b)>0 && mpz_sizeinbase(a,2)<=128 && mpz_sizeinbase(b,2)<=128) {
        mpz_get_str(p,16,a);
        mpz_get_str(q,16,b);
    } else ok=0;
    mpz_clears(a,b,n,NULL);
    return ok;
}
