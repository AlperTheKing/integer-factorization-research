#include <stdint.h>
#include <flint/ulong_extras.h>
#include <flint/fmpz.h>

typedef struct { uint64_t hi, lo; } words;
int proof_screen(words n) {
    if (!n.hi) return n_is_prime(n.lo);
    return n_ll_is_prime(n.hi,n.lo);
}
int proof_full(words n) {
    fmpz_t z;
    fmpz_init(z);
    fmpz_set_uiui(z,n.hi,n.lo);
    /* The preliminary two-limb test already accepted base 2. Screen its
       survivors with a Lucas test before the potentially long exact proof.
       A passing Lucas condition alone never accepts a cofactor. */
    int prime=fmpz_is_probabprime_lucas(z) && fmpz_is_prime(z);
    fmpz_clear(z);
    return prime;
}

/* Keep all proven factors from a bounded split. An unsplit composite
   contributes no order credit. The input has already been trial-divided. */
static void word_parts(uint64_t n,uint64_t *out,size_t *count) {
    if (n_is_prime(n)) {
        for (size_t i=0;i<*count;++i) if (out[i]==n) return;
        /* At most 15 distinct primes divide a 64-bit word. */
        out[(*count)++]=n;
        return;
    }
    uint64_t root=n_sqrt(n);
    if (root*root==n) {word_parts(root,out,count); return;}
    ulong factor=0;
    if (!n_factor_pollard_brent_single(&factor,n,1,1,4096) ||
        factor<=1 || factor>=n || n%factor)
        factor=n_factor_SQUFOF(n,4096);
    if (factor>1 && factor<n && n%factor==0) {
        word_parts(factor,out,count);
        word_parts(n/factor,out,count);
    }
}
size_t proof_word_factors(uint64_t n,uint64_t *out) {
    size_t count=0;
    if (n>1) word_parts(n,out,&count);
    return count;
}

/* Positive bits certify each indicated prime power. A failed Fermat or
   inert Lucas end condition is a compositeness witness. */
int64_t proof_witness(words n,int plus,uint64_t base,const words *exps,size_t count) {
    fmpz_t nn,b,e,x,y,g;
    fmpz_init(nn); fmpz_init(b); fmpz_init(e);
    fmpz_init(x); fmpz_init(y); fmpz_init(g);
    fmpz_set_uiui(nn,n.hi,n.lo);
    fmpz_set_ui(b,base);
    int64_t result=0;
    if (plus) {
        fmpz_set_ui(x,base*base-4);
        if (fmpz_jacobi(x,nn)!=-1) goto done;
        fmpz_add_ui(e,nn,1);
        fmpz_lucas_chain(x,y,b,e,nn);
        if (!fmpz_equal_ui(x,2)) {result=-1; goto done;}
    } else {
        fmpz_sub_ui(e,nn,1);
        fmpz_powm(x,b,e,nn);
        if (!fmpz_is_one(x)) {result=-1; goto done;}
    }
    for (size_t i=0;i<count;++i) {
        fmpz_set_uiui(e,exps[i].hi,exps[i].lo);
        if (plus) fmpz_lucas_chain(x,y,b,e,nn);
        else fmpz_powm(x,b,e,nn);
        fmpz_sub_ui(x,x,plus?2:1);
        fmpz_gcd(g,x,nn);
        if (fmpz_is_one(g)) result|=INT64_C(1)<<i;
        else if (!fmpz_equal(g,nn)) {result=-1; goto done;}
    }
done:
    fmpz_clear(nn); fmpz_clear(b); fmpz_clear(e);
    fmpz_clear(x); fmpz_clear(y); fmpz_clear(g);
    return result;
}
