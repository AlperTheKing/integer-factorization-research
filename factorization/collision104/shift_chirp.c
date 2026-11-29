#include "shift_chirp.h"
#include "stage_packing.h"

static CWord unit_pow(const Mod *m,CWord x,CWord exponent)
{
    CWord out=m->one;
    while (exponent) {
        if (exponent&1) out=multiply(m,out,x);
        exponent>>=1;
        if (exponent) x=multiply(m,x,x);
    }
    return out;
}

/* Invert a unit of the Montgomery ring. Zero indicates a nonunit. */
static CWord invert_unit(const Mod *m,CWord x)
{
    uint64_t nr[2]={(uint64_t)m->n,(uint64_t)(m->n>>64)};
    uint64_t xr[2]={(uint64_t)x,(uint64_t)(x>>64)};
    mpz_t a,n; mpz_inits(a,n,NULL);
    mpz_import(n,2,-1,8,0,0,nr); mpz_import(a,2,-1,8,0,0,xr);
    CWord result=0;
    if (mpz_invert(a,a,n)) {
        mpz_mul_2exp(a,a,256); mpz_mod(a,a,n);
        size_t len; uint64_t out[2]={0};
        mpz_export(out,&len,-1,8,0,0,a);
        result=((CWord)out[1]<<64)|out[0];
    }
    mpz_clears(a,n,NULL);
    return result;
}

void shift_chirp_base(ShiftWord n,unsigned bound,const uint16_t *primes,unsigned count,
                      ShiftWord *z,ShiftWord *zi)
{
    Mod m=modulus(n);
    CWord x=twice(&m,m.one);
    for (unsigned i=0;i<count && primes[i]<=bound;++i) {
        unsigned prime=primes[i],e=prime;
        while (e<=bound/prime) e*=prime;
        x=unit_pow(&m,x,e);
    }
    *z=x; *zi=invert_unit(&m,x);
    if (!*zi) abort();
}

size_t shift_chirp_bytes(unsigned span,int grid)
{
    unsigned degree=2*span+(grid ? 2 : 0);
    unsigned base=grid ? 2*span : span/4;
    return 16*(degree+1)+64*(2*degree+span+1)+2*sizeof(CWord)*(base+1);
}

/* Unscaled monic product of X-q^j, 0<=j<h. Avoid n-dependent divisions
   in each coefficient. Only the inverse of the total suffix is needed.
   A nonunit total invokes division-free geometric doubling instead. */
static void geometric_poly(Poly *p,const Mod *m,CWord q,CWord qi,unsigned h,CWord *f,
                           CWord *suffix,CollisionStats *st)
{
    CWord power=unit_pow(m,q,h);
    suffix[h]=m->one;
    for (unsigned k=h;k>0;--k) {
        suffix[k-1]=multiply(m,suffix[k],difference(m,power,m->one));
        power=multiply(m,power,qi);
    }
    CWord inv=invert_unit(m,suffix[0]);
    if (inv) {
        CWord chirp=inv,step=m->one;
        for (unsigned k=0;k<=h;++k) {
            CWord x=multiply(m,chirp,multiply(m,suffix[h-k],suffix[k]));
            f[h-k]=(k&1) ? difference(m,0,x) : x;
            chirp=multiply(m,chirp,step); step=multiply(m,step,q);
        }
        return;
    }
    CWord qk=q;
    f[0]=m->n-m->one; f[1]=m->one;
    for (unsigned k=1;k<h;k*=2) {
        CWord c=m->one;
        for (unsigned i=k+1;i>0;--i) {
            pack(p->left,i-1,f[i-1]);
            pack(p->right,i-1,multiply(m,f[i-1],c));
            c=multiply(m,c,qk);
        }
        convolution(p,k+1,k+1,st);
        for (unsigned i=0;i<=2*k;++i) f[i]=unpack_product(m,p->product,i);
        qk=multiply(m,qk,qk);
    }
}

static void scale_poly(const Mod *m,const CWord *f,unsigned h,CWord scale,CWord *out)
{
    CWord c=scale;
    for (unsigned j=h;j>0;--j) {
        out[j-1]=multiply(m,f[j-1],c);
        c=multiply(m,c,scale);
    }
}

static void linear_factor(const Mod *m,CWord *f,unsigned degree,CWord root)
{
    f[degree+1]=f[degree];
    for (unsigned k=degree;k>0;--k) f[k]=difference(m,f[k-1],multiply(m,root,f[k]));
    f[0]=difference(m,0,multiply(m,root,f[0]));
}

static void baby_poly(Poly *p,const Mod *m,CWord z,CWord zi,unsigned h,int grid,CollisionStats *st)
{
    unsigned base=grid ? 2*h : h/4;
    CWord *work=malloc(2*(base+1)*sizeof(CWord));
    if (!work) abort();
    CWord *suffix=work+base+1;
    CWord step=grid ? z : unit_pow(m,z,30),si=grid ? zi : unit_pow(m,zi,30);
    geometric_poly(p,m,step,si,base,work,suffix,st);
    if (grid) {
        scale_poly(m,work,base,unit_pow(m,zi,h),p->coeff);
        p->coeff[base]=m->one;
        linear_factor(m,p->coeff,base,unit_pow(m,z,h));
        linear_factor(m,p->coeff,base+1,m->one);
    } else {
        int low=-(int)(15*base);
        unsigned used=0;
        /* One representative for every unit class modulo 30. The first
           signed exponent is in [low,low+30). Each class has base terms. */
        CWord scale=unit_pow(m,zi,(unsigned)-low);
        for (int j=low;j<low+30;++j) {
            if (j%2 && j%3 && j%5) {
                scale_poly(m,work,base,scale,p->coeff+used);
                used+=base;
            }
            scale=multiply(m,scale,z);
        }
        if (used!=p->degree) abort();
        for (unsigned width=base;width<used;width*=2)
            for (unsigned i=0;i<used;i+=2*width) merge_monic(p,m,i,width,width,st);
        p->coeff[used]=m->one;
    }
    free(work);
}

/* Evaluate the baby polynomial at v^(h+1), 0<=h<span. v^j shifts all
   coefficients so the values start at h=1. Every output is scaled by a unit. */
static void evaluate(Poly *p,const Mod *m,CWord v,CWord vi,unsigned span,CollisionStats *st)
{
    unsigned r=p->degree;
    CWord c=m->one,step=v;
    for (unsigned i=0;i<=r;++i) {
        pack(p->left,r-i,multiply(m,p->coeff[i],c));
        c=multiply(m,c,step); step=multiply(m,step,vi);
    }
    c=step=m->one;
    for (unsigned i=0;i<r+span;++i) {
        pack(p->right,i,c);
        c=multiply(m,c,step); step=multiply(m,step,v);
    }
    convolution(p,r+1,r+span,st);
}

ShiftWord shift_chirp_scan(ShiftWord n,ShiftWord z,ShiftWord zi,unsigned span,ShiftWord stride,
                           int grid,ShiftStats *stats,void *user,
                           ShiftWord (*row_replay)(void *,unsigned))
{
    if (span<4 || span>8192 || (span&(span-1)) || grid<0 || grid>1) abort();
    Mod m=modulus(n);
    Poly p={0}; CollisionStats packing={0};
    poly_space(&p,2*span+2*grid,span,&packing);
    baby_poly(&p,&m,z,zi,span,grid,&packing);
    CWord v=unit_pow(&m,z,stride),vi=unit_pow(&m,zi,stride);
    evaluate(&p,&m,v,vi,span,&packing);
    stats->comparisons=(uint64_t)span*(span+grid);
    CWord factor=0;
    for (unsigned first=0;first<span && !factor;first+=128) {
        unsigned end=first+128<span ? first+128 : span;
        CWord product=m.one;
        for (unsigned i=first;i<end;++i)
            product=multiply(&m,product,unpack_product(&m,p.product,p.degree+i));
        ++stats->gcds;
        CWord g=gcd_word(product,n);
        if (g==n) {
            ++stats->saturation;
            for (unsigned i=first;i<end && !factor;++i) {
                ++stats->gcds;
                g=gcd_word(unpack_product(&m,p.product,p.degree+i),n);
                if (g>1) factor=g==n ? row_replay(user,i+1) : g;
            }
        } else if (g>1) factor=g;
    }
    poly_clear(&p);
    return factor;
}
