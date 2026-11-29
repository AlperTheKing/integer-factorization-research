#include "stage_packing.h"

static void poly_init(Poly *p,const Mod *m,unsigned terms,CollisionStats *st)
{
    unsigned d=1;
    while (4*d*d<=terms) d*=2;
    poly_space(p,d,terms/d,st);
    p->coeff[0]=m->n-m->one; p->coeff[1]=m->one;
    /* F_{2h}(X) = F_h(X) * 2^{h*h} F_h(X/2^h). */
    for (unsigned h=1;h<d;h*=2) {
        CWord c=m->one,step=power_two(m,h,0);
        for (unsigned j=h+1;j>0;--j) {
            unsigned i=j-1;
            pack(p->left,i,p->coeff[i]);
            pack(p->right,i,multiply(m,c,p->coeff[i]));
            c=multiply(m,c,step);
        }
        convolution(p,h+1,h+1,st);
        for (unsigned j=0;j<=2*h;++j) p->coeff[j]=unpack_product(m,p->product,j);
    }
    CWord c=m->one,step=m->one,stride=power_two(m,d,0);
    for (unsigned j=0;j<=d;++j) {
        p->coeff[j]=multiply(m,p->coeff[j],c);
        c=multiply(m,c,step); step=multiply(m,step,stride);
    }
    c=step=m->one; stride=power_two(m,d,1);
    for (unsigned j=0;j<d+p->giants;++j) {
        pack(p->right,j,c);
        c=multiply(m,c,step); step=multiply(m,step,stride);
    }
}

static CWord poly_search(Poly *p,Search *s,unsigned terms)
{
    const Mod *m=&s->mod;
    CWord c=m->one,product=m->one;
    unsigned d=p->degree,full=p->giants*d;
    for (unsigned j=0;j<=d;++j) {
        pack(p->left,d-j,multiply(m,c,p->coeff[j]));
        c=multiply(m,c,s->target);
    }
    convolution(p,d+1,d+p->giants,s->stats);
    for (unsigned i=0;i<p->giants;++i)
        product=multiply(m,product,unpack_product(m,p->product,d+i));
    s->stats->products+=p->giants;
    s->stats->terms+=full;
    ++s->stats->gcds;
    CWord g=gcd_word(product,m->n);
    if (g==m->n) {
        ++s->stats->saturations;
        for (unsigned i=0;i<p->giants;++i) {
            ++s->stats->gcds;
            g=gcd_word(unpack_product(m,p->product,d+i),m->n);
            if (g==m->n) g=replay(s,i*d,d,power_two(m,i*d,0));
            if (g>1) return g;
        }
    } else if (g>1) return g;
    if (full==terms) return 0;
    return grouped(s,full,terms-full,d,power_two(m,full,0));
}
