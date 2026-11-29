#ifndef COLLISION104_PACKING_H
#define COLLISION104_PACKING_H
#include "stage_mont.h"
#include <stdlib.h>
#include <string.h>

/* Geometric multipoint evaluation of one common baby polynomial. The packed
   convolutions use GMP's integer multiplication, with 256 bits per digit. */
#include <gmp.h>
_Static_assert(GMP_NUMB_BITS==64 && sizeof(mp_limb_t)==8,"64-bit GMP limbs required");

typedef struct {
    unsigned degree,giants;
    CWord *coeff;
    mp_limb_t *left,*right,*product;
} Poly;

static inline void pack(mp_limb_t *dst,unsigned i,CWord x)
{
    dst[4*i]=(uint64_t)x;
    dst[4*i+1]=(uint64_t)(x>>64);
    dst[4*i+2]=dst[4*i+3]=0;
}

/* Each coefficient is a sum of fewer than 65536 products. Its high 128 bits
   are <N for N<2^104. Reduce the low half by Montgomery REDC, then add
   the high half. Both inputs to every convolution are in Montgomery form. */
static inline CWord unpack_product(const Mod *m,const mp_limb_t *digits,unsigned i)
{
    const mp_limb_t *v=digits+4*i;
    CWord x=(CWord)v[1]<<64|v[0];
    for (unsigned j=0;j<2;++j) {
        uint64_t f=(uint64_t)x*m->ni;
        CWord carry=((CWord)f*(uint64_t)m->n+(uint64_t)x)>>64;
        x=(x>>64)+(CWord)f*(m->n>>64)+carry;
    }
    if (x>=m->n) x-=m->n;
    x+=((CWord)v[3]<<64)|v[2];
    return x>=m->n ? x-m->n : x;
}

static void convolution(Poly *p,unsigned left,unsigned right,CollisionStats *st)
{
    if (right>=left)
        mpn_mul(p->product,p->right,4*right,p->left,4*left);
    else
        mpn_mul(p->product,p->left,4*left,p->right,4*right);
    ++st->convolutions;
}

static void poly_space(Poly *p,unsigned d,unsigned giants,CollisionStats *st)
{
    p->degree=d; p->giants=giants;
    size_t left=4*(d+1),right=4*(d+p->giants),product=left+right;
    p->coeff=malloc((d+1)*sizeof(CWord));
    p->left=malloc(left*sizeof(mp_limb_t));
    p->right=malloc(right*sizeof(mp_limb_t));
    p->product=malloc(product*sizeof(mp_limb_t));
    if (!p->coeff || !p->left || !p->right || !p->product) abort();
    st->scratch_bytes=(d+1)*sizeof(CWord)+(left+right+product)*sizeof(mp_limb_t);
}

static void poly_clear(Poly *p)
{
    free(p->product); free(p->right); free(p->left); free(p->coeff);
}

static inline CWord add_residue(const Mod *m,CWord a,CWord b)
{
    CWord sum=a+b;
    return sum>=m->n ? sum-m->n : sum;
}

/* The two monic polynomials are consecutive. Only the coefficients below
   their leading terms are stored. Results replace these same n+b cells. */
static void merge_monic(Poly *p,const Mod *m,unsigned first,unsigned n,unsigned b,CollisionStats *st)
{
    CWord *a=p->coeff+first,*right=a+n;
    if (n<=8) {
        CWord tmp[16]={0};
        for (unsigned i=0;i<n;++i) {
            tmp[i+b]=add_residue(m,tmp[i+b],a[i]);
            for (unsigned j=0;j<b;++j)
                tmp[i+j]=add_residue(m,tmp[i+j],multiply(m,a[i],right[j]));
        }
        for (unsigned j=0;j<b;++j) tmp[n+j]=add_residue(m,tmp[n+j],right[j]);
        memcpy(a,tmp,(n+b)*sizeof(*a));
    } else {
        for (unsigned i=0;i<n;++i) pack(p->left,i,a[i]);
        pack(p->left,n,m->one);
        for (unsigned i=0;i<b;++i) pack(p->right,i,right[i]);
        pack(p->right,b,m->one);
        convolution(p,n+1,b+1,st);
        for (unsigned j=0;j<n+b;++j) a[j]=unpack_product(m,p->product,j);
    }
}

#endif
