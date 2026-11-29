#include "norm_panel.h"
#include "../subsum104/subsum.h"
#include <limits.h>
#include <math.h>
#include <string.h>

typedef __int128 Signed;
enum { MAX_RADIUS=256, MAX_WIDTH=2*MAX_RADIUS+1 };
typedef struct {
    uint64_t mid, den, prev_den;
    Word x, prev_x;
    int orientation;
} Convergent;
typedef struct { Signed a,b,c; Word x, prev_x; } Polynomial; /* a*t²+2*b*t+c */
typedef struct { Word inverse, limit; } Divider;
static SssRelations *collector;

void norm_panel_open(void)
{
    if (collector) abort();
    collector=sss_relations_new();
    if (!collector) abort();
    sss_cache_init();
}

void norm_panel_close(void)
{
    sss_relations_free(collector);
    collector=NULL;
    sss_cache_clear();
}

/* At most 104 bits of x and n. Use one multiplication when the scalar fits;
   the general path also covers large partial quotients and vertex offsets. */
static Word scaled(Word x,uint64_t k,Word n)
{
    if (k==1) return x;
    if (k < (UINT64_C(1)<<24)) return (x*k)%n;
    Word result=0;
    while (k) {
        if (k&1) { result+=x; if (result>=n) result-=n; }
        x+=x;
        if (x>=n) x-=n;
        k>>=1;
    }
    return result;
}

static void advance(Convergent *s,uint64_t floor_root,Word n)
{
    uint64_t q=(floor_root+s->mid)/s->den;
    uint64_t next_mid=q*s->den-s->mid;
    Signed den=(Signed)s->prev_den+(Signed)q*((Signed)s->mid-next_mid);
    if (den<=0 || den>2*(Signed)floor_root+1) abort();
    Word x=scaled(s->x,q,n)+s->prev_x;
    if (x>=n) x-=n;
    s->prev_x=s->x;
    s->x=x;
    s->prev_den=s->den;
    s->den=(uint64_t)den;
    s->mid=next_mid;
    s->orientation=-s->orientation;
}

static uint64_t isqrt_word(Word n)
{
    uint64_t s=(uint64_t)sqrt((double)n);
    while ((Word)s*s>n) --s;
    while ((Word)(s+1)*(s+1)<=n) ++s;
    return s;
}

static Polynomial choose(Convergent *state,Word n,uint64_t root,uint64_t target,
                         unsigned radius,unsigned count)
{
    Convergent best=*state;
    uint64_t distance=UINT64_MAX;
    for (unsigned j=0;j<count;++j) {
        uint64_t size=state->den*radius;
        uint64_t diff=size>target ? size-target : target-size;
        if (diff<distance) { best=*state; distance=diff; }
        advance(state,root,n);
    }
    Signed sign=best.orientation;
    return (Polynomial){-sign*best.den,sign*best.mid,sign*best.prev_den,best.x,best.prev_x};
}

static unsigned modp(Signed v,unsigned p)
{
    int x=(int)(v%(Signed)p);
    return x<0 ? (unsigned)(x+(int)p) : (unsigned)x;
}

static unsigned invp(unsigned x,unsigned p)
{
    int u=(int)p,v=(int)x,r=0,s=1;
    while (v) {
        int q=u/v;
        int next=u-q*v, coeff=r-q*s;
        u=v; v=next; r=s; s=coeff;
    }
    if (u!=1) abort();
    return (unsigned)(r<0 ? r+(int)p : r);
}

static unsigned ctz_word(Word x)
{
    return (uint64_t)x ? (unsigned)__builtin_ctzll((uint64_t)x) :
        64u+(unsigned)__builtin_ctzll((uint64_t)(x>>64));
}

static void mark(Word residual[],Word support[],unsigned size,unsigned start,
                 unsigned p,unsigned j,Divider divider)
{
    for (unsigned i=start;i<size;i+=p) {
        Word v=residual[i];
        if (!v) abort(); /* every norm is nonzero for nonsquare n and primitive coordinates */
        if (p==2) v >>= ctz_word(v);
        else {
            do { v *= divider.inverse; } while (v*divider.inverse<=divider.limit);
        }
        residual[i]=v;
        support[i]|=(Word)1<<j;
    }
}

static Word run_polynomial(const SssBase *base,const Divider divisors[],Polynomial f,
                           int64_t left,unsigned size,SssStats *stats
#ifdef CFRAC_ORDER_PANEL
                           ,unsigned order_den
#endif
                           )
{
    Signed values[MAX_WIDTH];
    Word residual[MAX_WIDTH],support[MAX_WIDTH]={0};
#ifdef CFRAC_ORDER_PANEL
    /* f.b is the signed complete-quotient numerator P. */
    Signed linear = (2/order_den)*f.b;
#else
    Signed linear = 2*f.b;
#endif
    Signed value=(f.a*left+linear)*left+f.c;
    Signed difference=f.a*(2*(Signed)left+1)+linear;
    for (unsigned i=0;i<size;++i) {
        if (!value) abort();
        values[i]=value;
        residual[i]=(Word)(value<0 ? -value : value);
        value+=difference;
        difference+=2*f.a;
    }
    ++stats->progressions;
    stats->candidates+=size;
    for (unsigned j=0;j<SSS_FB;++j) {
        unsigned p=base->p[j], a=modp(f.a,p), b=modp(f.b,p), c=modp(f.c,p);
        unsigned offset=modp(left,p),roots[2],nr=0;
#ifdef CFRAC_ORDER_PANEL
        if (p==2) {
            unsigned l=modp(linear,p);
            for (unsigned t=0;t<2;++t) if (!((a*t+l*t+c)&1)) roots[nr++]=t;
        } else if (!a) {
            unsigned l=(2/order_den)*b%p;
            if (l) roots[nr++]=(p-c)*invp(l,p)%p;
            else if (!c) abort(); /* A unimodular basis preserves content one. */
        } else {
            unsigned sq=base->root[j], inv=invp(order_den*a%p,p);
            roots[nr++]=(p+sq-b)*inv%p;
            if (sq) roots[nr++]=(2*p-sq-b)*inv%p;
        }
#else
        if (p==2) {
            for (unsigned t=0;t<2;++t) if (!((a*t+c)&1)) roots[nr++]=t;
        } else if (!a) {
            if (!b) abort(); /* b²-ac=n, p does not divide n */
            roots[nr++]=(p-c)*invp(2*b%p,p)%p;
        } else {
            unsigned sq=(base->root[j]+(unsigned)(base->ceil_root%p))%p;
            unsigned inv=invp(a,p);
            roots[nr++]=(p+sq-b)*inv%p;
            roots[nr++]=(2*p-sq-b)*inv%p;
        }
#endif
        for (unsigned z=0;z<nr;++z)
            mark(residual,support,size,(roots[z]+p-offset)%p,p,j,divisors[j]);
    }
    for (unsigned i=0;i<size;++i) {
        if (residual[i]>=128*base->p[SSS_FB-1]) continue;
        uint8_t exp[SSS_FB]={0};
        Word v=(Word)(values[i]<0 ? -values[i] : values[i]),bits=support[i];
        while (bits) {
            unsigned j=ctz_word(bits);
            bits&=bits-1;
            if (!j) { exp[0]=(uint8_t)ctz_word(v); v>>=exp[0]; }
            else {
                Divider d=divisors[j];
                do { v*=d.inverse; ++exp[j]; } while (v*d.inverse<=d.limit);
            }
        }
        if (v!=residual[i] || !v) abort();
        int64_t t=left+i;
        Word x=scaled(f.x,(uint64_t)(t<0 ? -t : t),base->n);
        x=(t<0 ? base->n-x : x)+f.prev_x;
        if (x>=base->n) x-=base->n;
        if (v==1) ++stats->full; else ++stats->partial;
#ifdef CFRAC_NORM_TRACE
        extern void norm_observation(Word,Word,Signed,Word);
        norm_observation(base->n,x,values[i],v);
#endif
        Word d=sss_relation(collector,x,values[i]<0,exp,(unsigned)v);
        if (d) return d;
    }
    return 0;
}

#ifdef CFRAC_ORDER_PANEL
#include "order_panel.inc"
#else
CfWord norm_panel_split(CfWord n,unsigned radius,unsigned count,unsigned family,CfStats *out)
{
    if (!collector || radius<1 || radius>MAX_RADIUS || !count || count>64 || family>2) abort();
    SssStats s={0};
    SssBase base;
    Word d=sss_cached_base(&base,n);
    if (out) memset(out,0,sizeof(*out));
    if (d) return d;
    Divider divs[SSS_FB]={{0}};
    for (unsigned i=1;i<SSS_FB;++i) {
        unsigned p=base.p[i];
        Word x=p;
        for (unsigned j=0;j<6;++j) x*=2-p*x;
        divs[i]=(Divider){x,~(Word)0/p};
    }
    sss_relations_reset(collector,&base,&s);
    uint64_t root=base.ceil_root-1,target=isqrt_word(2*n);
    Convergent cf={root,(uint64_t)(n-(Word)root*root),1,root,1,1};
    unsigned size=2*radius+1;
    for (unsigned j=0;j<count && !d;++j) {
        Polynomial f;
        int64_t left;
        if (!family) {
            f=(Polynomial){1,root,(Signed)((Word)root*root)-(Signed)n,1,root};
            left=(j&1) ? -(int64_t)(j/2+1)*size : (int64_t)(j/2)*size;
        } else {
            f=choose(&cf,n,root,target,radius,family==2 ? radius : 1);
            /* -b/a = mid/den is nonnegative at either orientation. */
            uint64_t b=(uint64_t)(f.b<0 ? -f.b : f.b),a=(uint64_t)(f.a<0 ? -f.a : f.a);
            left=(int64_t)((2*b+a)/(2*a))-radius;
        }
        d=run_polynomial(&base,divs,f,left,size,&s);
    }
    if (out) {
        out->steps=s.candidates; out->smooth=s.full; out->partials=s.partial;
        out->paired=s.pairs; out->dependencies=s.dependencies;
        out->cross_pairs=s.duplicates; out->cross_dependencies=s.capacity_drops;
        out->k[0]=(unsigned)s.progressions; out->k[1]=base.p[SSS_FB-1];
    }
    return d;
}

#endif
