#include "shift.h"
#include "../cm104/cm_internal.h"
#include <math.h>
#include <flint/fmpz.h>
#include <flint/fmpz_vec.h>
#include <flint/fmpz_mod_poly.h>
#include <flint/fmpz_mod.h>
#ifdef SHIFT_CHIRP
#include "shift_chirp.h"
#endif

enum { BLOCK = 128 };
static const uint16_t primes[] = {
    2,3,5,7,11,13,17,19,23,29,31,37,41,43,47,53,59,61,67,71,73,79,
    83,89,97,101,103,107,109,113,127,131,137,139,149,151,157,163,167,
    173,179,181,191,193,197,199,211,223,227,229,233,239,241,251,257,263,
    269,271,277,281,283,293,307,311,313,317,331,337,347,349,353,359,367,373,
    379,383,389,397,401,409,419,421,431,433,439,443,449,457,461,463,467,479,
    487,491,499,503,509,521,523,541,547,557,563,569,571,577,587,593,599,601,
    607,613,617,619,631,641,643,647,653,659,661,673,677,683,691,701,709,719,
    727,733,739,743,751,757,761,769,773,787,797,809,811,821,823,827,829,839,
    853,857,859,863,877,881,883,887,907,911,919,929,937,941,947,953,967,971,
    977,983,991,997,1009,1013,1019,1021
};

typedef struct {
    Ring ring;
    Word two, x, base, t;
    uint64_t start;
    ShiftStats *stats;
} Search;

static Word trace(Search *s, Word x, Word index)
{
    Ring *r=&s->ring;
    if (!index) return s->two;
    uint64_t high=(uint64_t)(index>>64);
    int top=high ? 127-__builtin_clzll(high) : 63-__builtin_clzll((uint64_t)index);
    Word a=x, b=sub(r,sqr(r,x),s->two);
    for (int i=top-1;i>=0;--i) {
        Word odd=sub(r,mul(r,a,b),x);
        if ((index>>i)&1) { a=odd; b=sub(r,sqr(r,b),s->two); }
        else { b=odd; a=sub(r,sqr(r,a),s->two); }
    }
    return a;
}

static Word primestep(Search *s, Word x, unsigned bound, int replay, Word *found)
{
    for (unsigned i=0;i<sizeof(primes)/sizeof(*primes) && primes[i]<=bound;++i) {
        unsigned p=primes[i], power=p;
        while (power<=bound/p) power*=p;
        if (!replay) { x=trace(s,x,power); continue; }
        for (unsigned k=power;k>1;k/=p) {
            x=trace(s,x,p);
            Word diffs[]={sub(&s->ring,x,s->two),add(&s->ring,x,s->two)};
            for (unsigned sign=0;sign<2;++sign) {
                ++s->stats->gcds;
                *found=proper_gcd(s->ring.n,diffs[sign]);
                if (*found) return x;
            }
        }
    }
    return x;
}

static uint64_t floor_root(Word n)
{
    uint64_t r=(uint64_t)sqrt((double)n);
    while ((Word)r*r>n) --r;
    while ((Word)(r+1)*(r+1)<=n) ++r;
    return r;
}

typedef struct { Word diff; unsigned h,j; } Slot;
typedef struct { Slot slot[BLOCK]; Word product; unsigned used; } Batch;

static Word flush(Search *s, Batch *b, Word step, int signed_grid)
{
    if (!b->used) return 0;
    Ring *r=&s->ring;
    ++s->stats->gcds;
    Word g=gcd_word(b->product,r->n);
    if (g!=r->n) {
        b->used=0; b->product=r->one;
        return g>1 ? g : 0;
    }
    ++s->stats->saturation;
    for (unsigned i=0;i<b->used;++i) {
        Slot e=b->slot[i];
        ++s->stats->gcds;
        g=gcd_word(e.diff,r->n);
        if (g==1) continue;
        if (g<r->n) { ++s->stats->recovered; return g; }
        // A trace equality can use opposite signs at two different primes.
        Word a=e.h*step;
        Word indices[]={a+e.j,a>=e.j ? a-e.j : e.j-a};
        for (unsigned j=0;j<2;++j) {
            Word delta=sub(r,trace(s,s->x,indices[j]),s->two);
            ++s->stats->gcds;
            g=proper_gcd(r->n,delta);
            if (g) { ++s->stats->recovered; return g; }
        }
        if (signed_grid && e.j%e.h==0) {
            uint64_t sum=s->start+e.j/e.h;
            Word delta=(Word)sum*sum-4*r->n;
            uint64_t y=floor_root(delta);
            if ((Word)y*y==delta && ((sum^y)&1)==0) {
                Word p=(sum-y)/2;
                if (p>1 && p*((sum+y)/2)==r->n) { ++s->stats->square_hit; return p; }
            }
        }
    }
    b->used=0; b->product=r->one;
    return 0;
}

static Word scan(Search *s, unsigned span, int signed_grid)
{
    Ring *r=&s->ring;
    unsigned char jval[129];
    unsigned nb,centers;
    Word step;
    if (signed_grid) {
        nb=span+1; centers=span; step=s->t;
        for (unsigned i=0;i<nb;++i) jval[i]=(unsigned char)i;
    } else {
        nb=4; centers=(span*span+3)/4; step=30;
        jval[0]=1; jval[1]=7; jval[2]=11; jval[3]=13;
    }
    Word baby[129], previous=s->two, current=s->x;
    for (unsigned j=0,next=0;next<nb;++j) {
        if (j==jval[next]) baby[next++]=previous;
        Word v=sub(r,mul(r,current,s->x),previous);
        previous=current; current=v;
    }
    Word giant_step=trace(s,s->x,step);
    previous=s->two; current=giant_step;
    Batch b={.product=r->one};
    for (unsigned h=1;h<=centers;++h) {
        for (unsigned i=0;i<nb;++i) {
            Word diff=sub(r,current,baby[i]);
            b.slot[b.used++]=(Slot){diff,h,jval[i]};
            b.product=mul(r,b.product,diff);
            ++s->stats->comparisons;
            if (b.used==BLOCK) {
                Word d=flush(s,&b,step,signed_grid);
                if (d) return d;
            }
        }
        Word v=sub(r,mul(r,current,giant_step),previous);
        previous=current; current=v;
    }
    return flush(s,&b,step,signed_grid);
}

static Word from_integer(const fmpz_t x)
{
    ulong high,low;
    fmpz_get_uiui(&high,&low,x);
    return ((Word)high<<64)|low;
}

/* Over a composite ring monic subproduct trees still need no inverse of a
   nonunit. Using Montgomery-scaled roots scales each row by a unit. */
static Word polynomial_scan(Search *s, unsigned hmax, int grid)
{
    Ring *r=&s->ring;
    unsigned wheel=30*(hmax/4);
    Word stride=grid ? s->t:wheel;
    unsigned nb=hmax+(unsigned)grid, jmax=grid ? hmax : wheel/2;
    fmpz *baby=_fmpz_vec_init(nb), *giant=_fmpz_vec_init(hmax), *values=_fmpz_vec_init(hmax);
    unsigned *indices=malloc(nb*sizeof(*indices));
    if (!indices) abort();
    unsigned used=0;
    Word old=s->two,v=s->x;
    for (unsigned j=0;j<=jmax;++j) {
        if (grid || ((j&1) && j%3 && j%5)) {
            if (used>=nb) abort();
            indices[used]=j;
            fmpz_set_uiui(baby+used++,(ulong)(old>>64),(ulong)old);
        }
        Word next=sub(r,mul(r,v,s->x),old);
        old=v; v=next;
    }
    if (used!=nb) abort();
    Word stride_trace=trace(s,s->x,stride);
    old=s->two; v=stride_trace;
    for (unsigned i=0;i<hmax;++i) {
        fmpz_set_uiui(giant+i,(ulong)(v>>64),(ulong)v);
        Word next=sub(r,mul(r,v,stride_trace),old);
        old=v; v=next;
    }
    fmpz_t mod;
    fmpz_init(mod);
    fmpz_set_uiui(mod,(ulong)(r->n>>64),(ulong)r->n);
    fmpz_mod_ctx_t ctx;
    fmpz_mod_ctx_init(ctx,mod);
    fmpz_mod_poly_t poly;
    fmpz_mod_poly_init(poly,ctx);
    fmpz_mod_poly_product_roots_fmpz_vec(poly,baby,nb,ctx);
    fmpz_mod_poly_evaluate_fmpz_vec_fast(values,poly,giant,hmax,ctx);
    s->stats->comparisons=(uint64_t)nb*hmax;
    Word d=0;
    for (unsigned start=0;start<hmax && !d;start+=BLOCK) {
        unsigned end=start+BLOCK<hmax ? start+BLOCK : hmax;
        Word product=r->one;
        for (unsigned i=start;i<end;++i) product=mul(r,product,from_integer(values+i));
        ++s->stats->gcds;
        d=gcd_word(product,r->n);
        if (d==1) { d=0; continue; }
        if (d!=r->n) break;
        ++s->stats->saturation;
        d=0;
        for (unsigned i=start;i<end && !d;++i) {
            ++s->stats->gcds;
            Word g=gcd_word(from_integer(values+i),r->n);
            if (g==1) continue;
            if (g!=r->n) { d=g; break; }
            Word target=from_integer(giant+i);
            Batch b={.product=r->one};
            for (unsigned j=0;j<nb && !d;++j) {
                Word diff=sub(r,target,from_integer(baby+j));
                b.slot[b.used++]=(Slot){diff,i+1,indices[j]};
                b.product=mul(r,b.product,diff);
                if (b.used==BLOCK || j+1==nb) d=flush(s,&b,stride,grid);
            }
        }
    }
    fmpz_mod_poly_clear(poly,ctx);
    fmpz_mod_ctx_clear(ctx);
    fmpz_clear(mod);
    _fmpz_vec_clear(values,hmax); _fmpz_vec_clear(giant,hmax); _fmpz_vec_clear(baby,nb);
    free(indices);
    return d;
}

#ifdef SHIFT_CHIRP
typedef struct { Search *s; Word stride; unsigned span; int grid; } Replay;

static Word replay_chirp_row(void *user, unsigned h)
{
    Replay *p=user;
    Search *s=p->s;
    Ring *r=&s->ring;
    Word target=trace(s,s->x,p->stride*h);
    Word old=s->two, v=s->x;
    unsigned limit=p->grid ? p->span : (unsigned)(p->stride/2);
    Batch b={.product=r->one};
    for (unsigned j=0;j<=limit;++j) {
        if (p->grid || ((j&1) && j%3 && j%5)) {
            Word diff=sub(r,target,old);
            b.slot[b.used++]=(Slot){diff,h,j};
            b.product=mul(r,b.product,diff);
            if (b.used==BLOCK) {
                Word d=flush(s,&b,p->stride,p->grid);
                if (d) return d;
            }
        }
        Word next=sub(r,mul(r,v,s->x),old);
        old=v; v=next;
    }
    return flush(s,&b,p->stride,p->grid);
}
#endif

ShiftWord shift_split(ShiftWord n, unsigned bound, unsigned span, unsigned policy, ShiftStats *stats)
{
    if (n<3 || !(n&1) || n>>104 || bound<2 || bound>1024 || !span || policy>13) abort();
#ifndef SHIFT_CHIRP
    if (policy>=12) abort();
#endif
    if (policy<8 ? span>128 : (span<4 || span>8192 || (span&(span-1)))) abort();
    ShiftStats scratch={0};
    if (!stats) stats=&scratch;
    *stats=(ShiftStats){0};
    Search s={.stats=stats};
    int lucas=policy<8 ? policy>=4 : (policy>=10 && policy<12);
    if (lucas && !(n%7)) { stats->stage=(n>7); return n>7 ? 7 : 0; }
    ring_init(&s.ring,n);
    Ring *r=&s.ring;
    s.two=add(r,r->one,r->one);
    if (lucas) {
        Word a=s.two;
        while (a%7) a+=n;
        s.base=a/7;
    } else {
        s.base=add(r,s.two,(r->one+((r->one&1) ? n : 0))>>1);
    }
    Word d=0;
#ifdef SHIFT_CHIRP
    Word z=0,zi=0;
    if (policy>=12) {
        shift_chirp_base(n,bound,primes,sizeof(primes)/sizeof(*primes),&z,&zi);
        s.x=add(r,z,zi);
    } else
#endif
    {
        s.x=primestep(&s,s.base,bound,0,&d);
    }
    Word ends[]={sub(r,s.x,s.two),add(r,s.x,s.two)};
    for (unsigned i=0;i<2;++i) {
        ++stats->gcds;
        d=proper_gcd(n,ends[i]);
        if (d) { stats->stage=1; return d; }
    }
    if (!ends[0] || !ends[1]) {
        primestep(&s,s.base,bound,1,&d);
        if (d) stats->stage=1;
        return d;
    }
#ifdef SHIFT_CHIRP
    if (policy>=12) {
        int grid=policy==13;
        Word stride=30*(span/4);
        if (grid) {
            s.start=1+floor_root(4*n-1);
            stride=n+1-s.start;
        }
        Replay p={&s,stride,span,grid};
        d=shift_chirp_scan(n,z,zi,span,stride,grid,stats,&p,replay_chirp_row);
        if (d) stats->stage=grid ? 3:2;
        return d;
    }
#endif
    unsigned mode=policy<8 ? policy%4 : (policy&1 ? 2 : 1);
    if (mode&1) {
        d=policy<8 ? scan(&s,span,0) : polynomial_scan(&s,span,0);
        if (d) { stats->stage=2; return d; }
    }
    if (mode&2) {
        s.start=1+floor_root(4*n-1);
        s.t=n+1-s.start;
        d=policy<8 ? scan(&s,span,1) : polynomial_scan(&s,span,1);
        if (d) stats->stage=3;
    }
    return d;
}
