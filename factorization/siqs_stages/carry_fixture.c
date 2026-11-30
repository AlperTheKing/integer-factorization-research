/* Isolated algebra and ABI checks using the same objects as the complete driver. */
#include <stdio.h>
#include <stdlib.h>
#include "bernsteinisms.h"
#include "lindep.h"
#include "carry_generated.h"

static void check(int condition, const char *what) {
    if (!condition) {
        fprintf(stderr, "%s\n", what);
        exit(1);
    }
}

static void paired_collection(void) {
    const long us[] = {9,10,-10,13,7,14,5,10};
    const long ys[] = {4,23,23,92,-28,-112,25,100};
    mpz_t n,z;
    mpz_inits(n,z,NULL);
    mpz_set_ui(n,77);
    mpz_set_ui(z,2);
    mpz_array_t *u=alloc_mpz_array(8), *y=alloc_mpz_array(8), *as=alloc_mpz_array(1);
    uint32_array_t *a=alloc_uint32_array(8);
    u->length = y->length = a->length = 8;
    as->length = 1;
    mpz_set_ui(as->data[0],1);
    for (unsigned i=0; i<8; ++i) {
        mpz_set_si(u->data[i],us[i]);
        mpz_set_si(y->data[i],ys[i]);
        a->data[i]=0;
    }
    mpz_array_t *xx[2], *yy[2];
    uint32_array_t *aa[2];
    uint32_t *den=calloc(8,sizeof(*den));
    check(den!=NULL,"fixture allocation");
    for (unsigned k=0; k<2; ++k) {
        xx[k]=alloc_mpz_array(8); yy[k]=alloc_mpz_array(8); aa[k]=alloc_uint32_array(8);
        lp_table_t *table=alloc_lp_table(64);
        if (k) bern_21_rt_pairs_lp_siqs_carry(n,table,xx[k],yy[k],aa[k],u,y,a,as,z,den);
        else bern_21_rt_pairs_lp_siqs(n,table,xx[k],yy[k],aa[k],u,y,a,as,z);
        check(xx[k]->length==3 && yy[k]->length==3 && aa[k]->length==3,"pair count");
        free_lp_table(table);
    }
    check(den[0]==0 && den[1]==23 && den[2]==25,"smooth, prime and composite residual tags");
    check(mpz_cmp_ui(xx[1]->data[1],130)==0 && mpz_cmp_ui(xx[1]->data[2],50)==0,
          "unscaled matched numerators");
    restore_carry_rows(xx[1],&den,n);
    check(den==NULL,"retry sidecar reset");
    for (unsigned i=0; i<3; ++i) {
        check(!mpz_cmp(xx[0]->data[i],xx[1]->data[i]),"original duplicate keys on retry");
        check(!mpz_cmp(yy[0]->data[i],yy[1]->data[i]),"original signed smooth part");
        check(aa[0]->data[i]==aa[1]->data[i],"original polynomial coefficient index");
    }
    for (unsigned k=0; k<2; ++k) {
        free_mpz_array(xx[k]); free_mpz_array(yy[k]); free_uint32_array(aa[k]);
    }
    free_mpz_array(u); free_mpz_array(y); free_mpz_array(as); free_uint32_array(a);
    mpz_clears(n,z,NULL);
}

static void check_dependency(unsigned p_bits,unsigned q_bits,int sparse) {
    const uint32_t den[] = {23,0,15000000,65537,8436537,1234,999983,5363,34,0,3,1237};
    const uint32_t size = (uint32_t)(sizeof(den)/sizeof(*den));
    mpz_t p,q,n,x,u,k;
    mpz_inits(p,q,n,x,u,k,NULL);
    mpz_setbit(p,p_bits); mpz_sub_ui(p,p,1);
    mpz_setbit(q,q_bits); mpz_sub_ui(q,q,1);
    mpz_mul(n,p,q);
    check(mpz_invert(k,p,q)!=0,"coprime Mersenne factors");
    mpz_mul_si(k,k,-4); mpz_mod(k,k,q); mpz_mul(x,k,p); mpz_add_ui(x,x,2);
    mpz_array_t *normal=alloc_mpz_array(size), *carried=alloc_mpz_array(size);
    normal->length=carried->length=size;
    uint32_array_t *base=alloc_uint32_array(1), *rows=alloc_uint32_array(size);
    rows->length=size; base->length=1; base->data[0]=2;
    decomp_t *decomp=alloc_decomp(size,1,sparse);
    add_to_decomp(decomp,0,0,2);
    sort_decomp(decomp);
    for (unsigned i=0; i<size; ++i) {
        if (i) mpz_set_ui(u,1); else mpz_set(u,x);
        if (i==3 || i==6) mpz_neg(u,u);
        mpz_set(normal->data[i],u);
        mpz_mul_ui(carried->data[i],u,den[i]?den[i]:1);
        if (den[i]) check(mpz_gcd_ui(NULL,n,den[i])==1,"unit fixture denominator");
        rows->data[i]=size-1-i;
    }
    uint32_array_list_t *deps=alloc_uint32_array_list(1);
    add_entry_in_uint32_array_list(rows,deps);
    mpz_array_t *stock=alloc_mpz_array(4), *trial=alloc_mpz_array(4);
    ecode_t e0=find_factors_decomp(stock,n,normal,decomp,deps,base);
    ecode_t e1=find_factors_decomp_carry(trial,n,carried,decomp,deps,base,den);
    check(e0==e1 && stock->length==2 && trial->length==2,"extraction counts and status");
    check(!mpz_cmp(stock->data[0],p),"predicted first gcd");
    for (unsigned i=0; i<2; ++i) check(!mpz_cmp(stock->data[i],trial->data[i]),"same gcd and cofactor");
    free_mpz_array(stock); free_mpz_array(trial); free_mpz_array(normal); free_mpz_array(carried);
    free_uint32_array_list(deps); free_uint32_array(base); free_decomp(decomp);
    mpz_clears(p,q,n,x,u,k,NULL);
}

int main(void) {
    paired_collection();
    check_dependency(31,19,0);
    check_dependency(61,31,1);
    check_dependency(89,61,0);
    check_dependency(89,61,1);
    puts("1 paired collection with retry, 4 dependency extractions");
    return 0;
}
