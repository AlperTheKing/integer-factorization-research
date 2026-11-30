/* Preserve products during the last squared-remainder pass so each
   saturated rough leaf can search the disjoint siblings on its root path. */
#include <gmp.h>
#include <stdint.h>
#include <stdlib.h>
#include <limits.h>

_Static_assert(ULONG_MAX == UINT64_MAX,"requires LP64 GMP");

typedef struct {
    size_t leaves,n,anchors;
    mpz_t *prod;
    const uint64_t *words;
    uint64_t *overlap,*witness;
    uint64_t queries;
} tree;

static void down(tree *t,size_t node,mpz_srcptr parent) {
    if (node>=t->leaves) {
        size_t i=node-t->leaves;
        if (i>=t->anchors && i<t->n) {
            mpz_t q;mpz_init(q);
            mpz_divexact_ui(q,parent,t->words[i]);
            t->overlap[i]=mpz_gcd_ui(NULL,q,t->words[i]);
            mpz_clear(q);
        }
        return;
    }
    mpz_t sq,rem;
    mpz_inits(sq,rem,NULL);
    for (size_t c=2*node;c<=2*node+1;c++) {
        mpz_mul(sq,t->prod[c],t->prod[c]);
        mpz_mod(rem,parent,sq);
        down(t,c,rem);
    }
    mpz_clears(sq,rem,NULL);
}

static uint64_t probe(tree *t,size_t pos,uint64_t r) {
    t->queries++;
    return mpz_gcd_ui(NULL,t->prod[pos],r);
}

static uint64_t split(tree *t,size_t leaf,uint64_t r) {
    for (size_t pos=leaf+t->leaves;pos>1;pos>>=1) {
        size_t sibling=pos^1;
        uint64_t g=probe(t,sibling,r);
        if (g==1) continue;
        if (g<r) return g;
        while (sibling<t->leaves) {
            size_t child=sibling*2;
            uint64_t d=probe(t,child,r);
            if (d>1 && d<r) return d;
            sibling=(d==r)?child:child+1;
        }
        /* No other distinct word can be divisible by this rough r on
           the declared bounded domain. A saturated leaf is an invariant failure. */
        return 0;
    }
    return 0;
}

int theory_last_overlaps(const uint64_t *words,size_t n,size_t anchors,
                         uint64_t *overlap,uint64_t *witness,uint64_t *queries) {
    if (!n || anchors>=n || !words || !overlap || !witness || !queries) return 0;
    size_t leaves=1;
    while (leaves<n) {if (leaves>SIZE_MAX/2) return 0;leaves*=2;}
    if (leaves>SIZE_MAX/(2*sizeof(mpz_t))) return 0;
    mpz_t *prod=malloc(2*leaves*sizeof(*prod));
    if (!prod) return 0;
    for (size_t i=1;i<2*leaves;i++) mpz_init(prod[i]);
    for (size_t i=0;i<leaves;i++) mpz_set_ui(prod[leaves+i],i<n?words[i]:1);
    for (size_t i=leaves;--i>0;) mpz_mul(prod[i],prod[2*i],prod[2*i+1]);
    tree t={leaves,n,anchors,prod,words,overlap,witness,0};
    down(&t,1,prod[1]);
    int ok=1;
    for (size_t i=anchors;i<n;i++) {
        if (overlap[i]==words[i]) {
            witness[i]=split(&t,i,words[i]);
            if (witness[i]<=1 || witness[i]>=words[i] || words[i]%witness[i]) {ok=0;break;}
        }
    }
    *queries=t.queries;
    for (size_t i=1;i<2*leaves;i++) mpz_clear(prod[i]);
    free(prod);
    return ok;
}
