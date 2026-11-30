/* The same bounded small-prime search and exact quotient for all policies. */
#include <dlfcn.h>
#include <gmp.h>
#include <flint/fmpz.h>
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <time.h>

#define MAX_DIVISOR 2047
enum policy { A4, MR, SQFT, FLINT, A4_EXACT, PARI };
typedef int (*decide_fn)(mpz_srcptr);
static decide_fn probable;
static unsigned short primes[MAX_DIVISOR + 1];
static unsigned prime_count;
extern int wide_pari_start(void);
extern int wide_pari_prime(mpz_srcptr q);

int wide_init(unsigned method, const char *path) {
    unsigned char composite[MAX_DIVISOR+1] = {0};
    for (unsigned i=2; i<=MAX_DIVISOR; ++i) {
        if (composite[i]) continue;
        primes[prime_count++]=(unsigned short)i;
        for (unsigned j=i*i; j<=MAX_DIVISOR; j+=i) composite[j]=1;
    }
    if (method == PARI) return wide_pari_start();
    if (method == FLINT) return 1;
    const char *symbol;
    switch(method) {
        case A4: case A4_EXACT: symbol="a4pair_mpz"; break;
        case MR: symbol="mrpair_mpz"; break;
        case SQFT: symbol="sqftpair_mpz"; break;
        default: return 0;
    }
    void *lib=dlopen(path,RTLD_LOCAL|RTLD_NOW);
    probable=lib ? (decide_fn)dlsym(lib,symbol) : NULL;
    if (!probable) { fprintf(stderr,"%s: %s\n",path,dlerror()); return 0; }
    return 1;
}

static int exact_flint(mpz_srcptr n) {
    fmpz_t x;
    fmpz_init(x);
    fmpz_set_mpz(x,n);
    int result=fmpz_is_prime(x);
    fmpz_clear(x);
    return result;
}

static int decide(unsigned method, mpz_srcptr x) {
    if (method==FLINT) return exact_flint(x);
    if (method==PARI) return wide_pari_prime(x);
    int v=probable(x);
    if (v<0 || v>2) { fprintf(stderr,"invalid verifier result %d\n",v); abort(); }
    if (v==2 && method==A4_EXACT) return exact_flint(x);
    return v;
}

/* Return 1 for a proper split, 0 for an unsupported shape, and -1 for
 * malformed input. A composite cofactor is emitted with its actual verdict. */
int wide_query(unsigned method,const char *hex,char *p_out,char *q_out,int *pv,int *qv) {
    mpz_t n,p,q;
    mpz_inits(n,p,q,NULL);
    int ok=-1;
    if (mpz_set_str(n,hex,16)!=0 || mpz_cmp_ui(n,2)<0) goto finish;
    ok=0;
    for (unsigned i=0;i<prime_count;i++) {
        unsigned long d=primes[i];
        if (!mpz_divisible_ui_p(n,d)) continue;
        mpz_set_ui(p,d);
        mpz_divexact_ui(q,n,d);
        if (mpz_cmp_ui(q,d)<=0) break;
        *pv=decide(method,p);
        *qv=decide(method,q);
        mpz_get_str(p_out,16,p);
        mpz_get_str(q_out,16,q);
        ok=1;
        break;
    }
finish:
    mpz_clears(n,p,q,NULL);
    return ok;
}

uint64_t wide_cpu_ns(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t)) abort();
    return UINT64_C(1000000000)*(uint64_t)t.tv_sec+(uint64_t)t.tv_nsec;
}
