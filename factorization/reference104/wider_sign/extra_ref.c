#include <gmp.h>
#include <stdbool.h>
#include <stdint.h>
#include <string.h>

extern int yama_wide(const uint64_t *, uint64_t *, uint64_t *, bool);

int parallel_factor(mpz_srcptr n, mpz_ptr p, mpz_ptr q, unsigned cap)
{
    if ((cap!=1 && cap!=2) || mpz_sgn(n)<=0 || mpz_even_p(n)) return 0;
    size_t bits=mpz_sizeinbase(n,2);
    if (bits<132 || bits>192) return 0;
    uint64_t input[3]={0}, left[3]={0}, right[3]={0};
    size_t count=0;
    mpz_export(input,&count,-1,sizeof(uint64_t),0,0,n);
    if (count>3 || !yama_wide(input,left,right,YAMA_AUTO)) return 0;
    mpz_import(p,3,-1,sizeof(uint64_t),0,0,left);
    mpz_import(q,3,-1,sizeof(uint64_t),0,0,right);
    return 1;
}
