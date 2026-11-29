#include "stage.h"

#include <limits.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>

#include "stage_mont.h"
typedef struct { uint8_t a,b; } Pair;
static const Pair oriented[COLLISION_PAIRS]={
    {1,1},{1,2},{2,1},{1,3},{3,1},{1,4},{4,1},{1,5},{5,1},{1,6},{2,3},
    {3,2},{6,1},{1,7},{7,1},{1,8},{8,1},{2,5},{5,2},{3,4},{4,3},{2,7},
    {7,2},{3,5},{5,3},{4,5},{5,4},{3,7},{7,3},{3,8},{8,3},{4,7},{7,4},
    {5,6},{6,5},{5,7},{7,5},{5,8},{8,5},{6,7},{7,6},{7,8},{8,7}
};

static uint64_t floor_root(CWord n)
{
    uint64_t s=(uint64_t)sqrt((double)n);
    while ((CWord)s*s>n) --s;
    while ((CWord)(s+1)*(s+1)<=n) ++s;
    return s;
}

typedef struct { Mod mod; Pair pair; uint64_t start; CWord rad,target; CollisionStats *stats; } Search;

/* A single whole-modulus equality can represent two local aliases or the
   actual factor sum. Test the associated integer identity in the latter case. */
static CWord single(Search *s,CWord diff,unsigned j)
{
    ++s->stats->gcds;
    CWord n=s->mod.n,d=gcd_word(diff,n);
    if (d==1) return 0;
    if (d==n) {
        ++s->stats->square_tests;
        uint64_t z=s->start+j;
        CWord delta=(CWord)z*z-s->rad;
        uint64_t b=floor_root(delta);
        if ((CWord)b*b!=delta || ((z^b)&1)) return 0;
        ++s->stats->gcds;
        d=gcd_word((z-b)/2,n);
        if (d==1 || d==n) { ++s->stats->gcds; d=gcd_word((z+b)/2,n); }
        if (d==1 || d==n) return 0;
    }
    s->stats->hit_offset=j;
    return d;
}

static CWord replay(Search *s,unsigned first,unsigned count,CWord baby)
{
    for (unsigned i=0;i<count;++i) {
        CWord d=single(s,difference(&s->mod,s->target,baby),first+i);
        if (d) return d;
        baby=twice(&s->mod,baby);
    }
    return 0;
}

static CWord grouped(Search *s,unsigned first,unsigned count,unsigned group,CWord baby)
{
    while (count) {
        unsigned span=count<group ? count : group;
        CWord initial=baby,prod=s->mod.one;
        for (unsigned i=0;i<span;++i) {
            prod=multiply(&s->mod,prod,difference(&s->mod,s->target,baby));
            baby=twice(&s->mod,baby);
        }
        s->stats->products+=span;
        s->stats->terms+=span;
        ++s->stats->gcds;
        CWord d=gcd_word(prod,s->mod.n);
        if (d==s->mod.n) {
            ++s->stats->saturations;
            d=replay(s,first,span,initial);
        }
        if (d>1) return d;
        first+=span; count-=span;
    }
    return 0;
}

typedef struct {
    CWord base[9],inverse[57];
    uint64_t root[57];
    unsigned ready;
} Targets;

static void make_target(Search *s,Targets *t,unsigned pairs)
{
    unsigned a=s->pair.a,b=s->pair.b,k=a*b;
    s->rad=4*k*s->mod.n;
    if (!t->root[k]) t->root[k]=1+floor_root(s->rad-1);
    s->start=t->root[k];
    if (pairs==1) { s->target=power_two(&s->mod,s->mod.n+1-s->start,0); return; }
    if (!t->ready) { t->base[1]=power_two(&s->mod,s->mod.n,0); t->ready=1; }
    while (t->ready<a) {
        unsigned j=t->ready++;
        t->base[j+1]=multiply(&s->mod,t->base[j],t->base[1]);
    }
    if (!t->inverse[k]) t->inverse[k]=power_two(&s->mod,s->start,1);
    CWord y=multiply(&s->mod,t->base[a],t->inverse[k]);
    for (unsigned j=0;j<b;++j) y=twice(&s->mod,y);
    s->target=y;
}

#include "stage_poly.inc"
#include "stage_collective.inc"

CollisionWord collision_split(CollisionWord n,unsigned pairs,unsigned terms,unsigned method,CollisionStats *out)
{
    if (n<=1 || n>>104 || !(n&1) || pairs>COLLISION_PAIRS || terms>COLLISION_MAX_TERMS || method>4) abort();
    CollisionStats st={.hit_offset=UINT_MAX};
    CWord d=0;
    if (pairs && terms && method==4) d=collective(modulus(n),pairs,terms,&st);
    else if (pairs && terms) {
        Search s={.mod=modulus(n),.stats=&st};
        Targets t={0};
        Poly poly={0};
        if (method==3) poly_init(&poly,&s.mod,terms,&st);
        for (unsigned j=0;j<pairs && !d;++j) {
            s.pair=oriented[j];
            make_target(&s,&t,pairs);
            ++st.pairs;
            if (method==0) {
                CWord baby=s.mod.one;
                for (unsigned i=0;i<terms && !d;++i) {
                    ++st.terms;
                    d=single(&s,difference(&s.mod,s.target,baby),i);
                    baby=twice(&s.mod,baby);
                }
            } else if (method==3) d=poly_search(&poly,&s,terms);
            else d=grouped(&s,0,terms,method==1 ? 32 : terms,s.mod.one);
            if (d) { st.hit_a=s.pair.a; st.hit_b=s.pair.b; }
        }
        if (method==3) poly_clear(&poly);
    }
    if (out) *out=st;
    return d;
}
