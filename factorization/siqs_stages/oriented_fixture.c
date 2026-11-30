#include "oriented.h"
#include <stdio.h>

// Exercise all modular roots and every ordered pair, including composite
// residuals with more than two square roots and residuals sharing a factor.
int main(void) {
    const unsigned long moduli[] = {15,35,77,101,143,221,65537};
    const unsigned long multipliers[] = {1,2,3,7};
    unsigned long counts[4] = {0};
    mpz_t n,d,u,v,w;
    mpz_inits(n,d,u,v,w,NULL);
    for (unsigned i=0;i<sizeof(moduli)/sizeof(*moduli);i++) {
        unsigned long N=moduli[i];
        mpz_set_ui(n,N);
        for (unsigned j=0;j<sizeof(multipliers)/sizeof(*multipliers);j++) {
            unsigned long D=N*multipliers[j];
            mpz_set_ui(d,D);
            for (unsigned long r=2;r<=100;r++) {
                unsigned long roots[100], nr=0;
                for (unsigned long a=0;a<r;a++) {
                    if (a*a%r == D%r) roots[nr++]=a;
                }
                for (unsigned long h=0;h<nr;h++) {
                    for (unsigned long l=0;l<nr;l++) {
                        unsigned long a=roots[h], b=roots[l];
                        mpz_set_si(u,(long)a-3*(long)r);
                        mpz_set_ui(v,b+2*r);
                        mpz_set_si(w,-123);
                        int s=oriented_pair(w,u,v,d,(uint32_t)r);
                        int expect=mpz_gcd_ui(NULL,u,r)!=1 ? 0 :
                                   a==b ? 1 : a+b==r ? -1 : 0;
                        if (s!=expect) abort();
                        if (s) {
                            oriented_reference(w,(int)r*s,u,v,d,n);
                            counts[s>0 ? 0 : 1]++;
                        } else {
                            if (mpz_cmp_si(w,-123)) abort();
                            counts[mpz_gcd_ui(NULL,n,r)==1 ? 2 : 3]++;
                        }
                    }
                }
            }
        }
    }
    mpz_clears(n,d,u,v,w,NULL);
    printf("%lu %lu %lu %lu\n",counts[0],counts[1],counts[2],counts[3]);
    return 0;
}
