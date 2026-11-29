#include "mix.h"
#include "wordform.h"
#include <stdlib.h>

enum { GEN = 4, ODDS = 4, TERMS = 1+GEN*ODDS };

static void square(WfForm *x, FsMixStats *s)
{
    wordform_square(x,x);
    ++s->squares;
}

static WfForm compose(const WfForm *x, const WfForm *y, FsMixStats *s)
{
    WfForm r;
    wordform_compose(&r,x,y);
    ++s->compositions;
    return r;
}

static WfForm pow_odd_lcm(WfForm g, FsMixStats *s)
{
    /* odd part of lcm(1,...,32), high bit (bit 42) already consumed. */
    const uint64_t m=UINT64_C(4512611027925);
    WfForm r=g;
    for (int i=41; i>=0; --i) {
        square(&r,s);
        if ((m>>i)&1) r=compose(&r,&g,s);
    }
    return r;
}

static void odd_powers(WfForm *out, const WfForm *base, FsMixStats *s)
{
    for (unsigned i=0; i<GEN; ++i) {
        unsigned j=1+ODDS*i;
        WfForm twice=base[i];
        square(&twice,s);
        out[j]=base[i];
        for (unsigned e=1; e<ODDS; ++e) out[j+e]=compose(&out[j+e-1],&twice,s);
    }
}

static int self_inverse(const WfForm *f)
{
    return f->b==0 || f->b==(int64_t)f->a || f->a==f->c;
}

static WfForm inverse(WfForm f)
{
    if (!self_inverse(&f)) f.b=-f.b;
    return f;
}

static unsigned matches(const WfForm *x, const WfForm *y)
{
    /* Same discriminant, hence (a,b) uniquely determines c. */
    if (x->a != y->a) return 0;
    if (x->b == y->b) return self_inverse(x) ? 3 : 1;
    return x->b == -y->b ? 2 : 0;
}

static FsWord recover(FsWord n, WfForm x, unsigned depth, FsMixStats *s)
{
    for (unsigned i=0; i<depth; ++i) {
        if (x.a==1) return 0;
        if (self_inverse(&x)) return fs_ambiguous_divisor(n,x.a,x.b,x.c);
        square(&x,s);
    }
    /* The checkpoint equality proves that the next power is the identity. */
    return 0;
}

FsWord fs_mix(FsWord n, unsigned k, FsMixStats *s)
{
    FsMixStats discard;
    if (!s) s=&discard;
    *s=(FsMixStats){0};
    WfForm base[GEN], initial[TERMS], projected[TERMS];
    unsigned char tried[TERMS][TERMS]={{0}};
    fmpz_t d;
    qfb_t seed;
    fmpz_init(d);
    qfb_init(seed);
    FsWord factor=0;
    for (unsigned i=0; i<GEN; ++i) {
        unsigned prime=0;
        factor=fs_generator(n,k,i,d,seed,&prime);
        if (factor) s->direct=1;
        if (factor || !prime) goto done;
        WfForm raw;
        wordform_import(&raw,seed);
        base[i]=pow_odd_lcm(raw,s);
        ++s->generators;
    }
    qfb_principal_form(seed,d);
    wordform_import(&initial[0],seed);
    projected[0]=initial[0];
    odd_powers(initial,base,s);
    for (unsigned depth=1; depth<=6; ++depth) {
        for (unsigned i=0; i<GEN; ++i) square(&base[i],s);
        if (depth!=1 && depth!=6) continue;
        odd_powers(projected,base,s);
        for (unsigned i=1; i<TERMS; ++i) {
            for (unsigned j=0; j<i; ++j) {
                unsigned mask=matches(&projected[i],&projected[j]);
                if (!j) mask &= 1;
                mask &= ~tried[i][j];
                tried[i][j] |= (unsigned char)mask;
                for (unsigned op=1; op<=2; ++op) {
                    if (!(mask&op)) continue;
                    ++s->collisions;
                    WfForm x=initial[i];
                    if (j) {
                        WfForm y=op==1 ? inverse(initial[j]) : initial[j];
                        x=compose(&x,&y,s);
                    }
                    factor=recover(n,x,depth,s);
                    if (factor) {
                        s->term1=i; s->term2=j; s->product=(op==2); s->depth=depth;
                        goto done;
                    }
                }
            }
        }
    }
done:
    qfb_clear(seed);
    fmpz_clear(d);
    if (factor && (factor<=1 || factor>=n || n%factor)) abort();
    return factor;
}
