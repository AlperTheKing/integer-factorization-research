/* Independent local-ring oracle for the scalar and monic-polynomial searches.
   Uses ordinary modular arithmetic and exhaustive slot enumeration on small
   moduli, including non-squarefree ones. Build via shift_native_check.sh. */
#include "shift.h"
#include <assert.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>

typedef struct { uint64_t real, imag; } Quad;
typedef struct { uint64_t n; int lucas; } Algebra;

static uint64_t gcd64(uint64_t a,uint64_t b)
{
    while (b) { uint64_t r=a%b; a=b; b=r; }
    return a;
}

static Quad multiply(Algebra m,Quad a,Quad b)
{
    uint64_t ac=(a.real*b.real)%m.n, bd=(a.imag*b.imag)%m.n;
    return (Quad){(ac+3*m.n-3*bd)%m.n,(a.real*b.imag+a.imag*b.real)%m.n};
}

static Quad power(Algebra m,Quad x,uint64_t e)
{
    Quad y={1,0};
    for (;e;e/=2) {
        if (e&1) y=multiply(m,x,y);
        x=multiply(m,x,x);
    }
    return y;
}

static uint64_t invmod(uint64_t x,uint64_t n)
{
    int64_t a=(int64_t)x,b=(int64_t)n,c=1,d=0;
    while (b) {
        int64_t q=a/b,r=a-q*b,k=c-q*d;
        a=b; b=r; c=d; d=k;
    }
    assert(a==1);
    return (uint64_t)((c+(int64_t)n)%(int64_t)n);
}

static uint64_t trace(Algebra m,Quad x)
{
    return m.lucas ? 2*x.real%m.n : (x.real+invmod(x.real,m.n))%m.n;
}

static uint64_t sqrt_floor(uint64_t n)
{
    uint64_t lo=0,hi=UINT32_MAX;
    while (lo<hi) {
        uint64_t mid=lo+(hi-lo+1)/2;
        if (mid*mid<=n) lo=mid; else hi=mid-1;
    }
    return lo;
}

static int stage1_test(Algebra m,Quad x,int *saturated)
{
    uint64_t a=trace(m,x);
    uint64_t gp=gcd64(a+m.n-2,m.n),gm=gcd64(a+2,m.n);
    *saturated=(gp==m.n || gm==m.n);
    return (gp>1 && gp<m.n) || (gm>1 && gm<m.n);
}

static int prime(unsigned a)
{
    for (unsigned d=2;d*d<=a;++d) if (!(a%d)) return 0;
    return a>=2;
}

enum { SINGLE=1, SIGNS=2, SQUARE=4 };
typedef struct { int stage,possibilities; } Expect;

static Expect direct(uint64_t n,unsigned bound,unsigned h,unsigned policy)
{
    int lucas=policy<8 ? policy>=4 : policy>=10;
    int grid=policy<8 ? (policy%4==2) : (policy&1);
    assert(h<=256 && n<((uint64_t)1<<27));
    if (lucas && n%7==0) return (Expect){n==7 ? 0 : 1,0};
    Algebra m={n,lucas};
    uint64_t w=lucas ? invmod(7,n) : 0;
    Quad x=lucas ? (Quad){w,4*w%n} : (Quad){2,0};
    int partial=0,saturated=0;
    for (unsigned p=2;p<=bound;++p) if (prime(p))
        for (unsigned k=p;k<=bound;k*=p) {
            x=power(m,x,p);
            partial|=stage1_test(m,x,&saturated);
        }
    if (stage1_test(m,x,&saturated) || (saturated && partial)) return (Expect){1,0};
    if (saturated) return (Expect){0,0};
    uint64_t start=1+sqrt_floor(4*n-1);
    unsigned wheel=policy>=8 ? 30*(h/4) : 30;
    uint64_t step=grid ? n+1-start : wheel;
    unsigned centers=(grid || policy>=8) ? h : (h*h+3)/4;
    unsigned largest=grid ? h : wheel/2;
    uint64_t babies[961];
    assert(largest<sizeof(babies)/sizeof(*babies));
    for (unsigned j=0;j<=largest;++j) babies[j]=trace(m,power(m,x,j));
    int opportunities=0;
    for (unsigned i=1;i<=centers;++i) {
        uint64_t giant=i*step,t=trace(m,power(m,x,giant));
        for (unsigned j=0;j<=largest;++j) {
            if (!grid && gcd64(j,30)!=1) continue;
            uint64_t g=gcd64(t+n-babies[j],n);
            if (g==1) continue;
            if (g<n) { opportunities|=SINGLE; continue; }
            uint64_t signs[2]={giant+j,giant>j ? giant-j : j-giant};
            for (unsigned k=0;k<2;++k) {
                uint64_t e=trace(m,power(m,x,signs[k]));
                uint64_t d=gcd64(e+n-2,n);
                if (d>1 && d<n) opportunities|=SIGNS;
            }
            if (grid && j%i==0) {
                uint64_t s=start+j/i, disc=s*s-4*n, b=sqrt_floor(disc);
                if (b*b==disc && !((s^b)&1) && (s-b)/2>1 &&
                    ((s-b)/2)*((s+b)/2)==n) opportunities|=SQUARE;
            }
        }
    }
    return (Expect){opportunities ? (grid ? 3 : 2) : 0,opportunities};
}

static uint64_t decisions,hits[4],saturations,recovered,squares,sign_only,square_only;
static unsigned run(uint64_t n,unsigned b,unsigned h,unsigned mode)
{
    Expect e=direct(n,b,h,mode);
    ShiftStats stats;
    uint64_t g=(uint64_t)shift_split(n,b,h,mode,&stats);
    assert(g==0 || (g>1 && g<n && n%g==0));
    if ((g!=0)!=(e.stage!=0) || stats.stage!=(unsigned)e.stage) {
        fprintf(stderr,"n=%" PRIu64 " B=%u H=%u policy=%u want=%d got=%u g=%" PRIu64 "\n",
                n,b,h,mode,e.stage,stats.stage,g);
        abort();
    }
    ++decisions; ++hits[e.stage];
    saturations+=stats.saturation; recovered+=stats.recovered; squares+=stats.square_hit;
    sign_only+=e.possibilities==SIGNS;
    square_only+=e.possibilities==SQUARE;
    return stats.stage;
}

int main(void)
{
    unsigned widths[]={4,8,16,32},bs[]={2,3,7,19,64,257,1024};
    for (unsigned n=3;n<2800;n+=2)
        for (unsigned group=0;group<2;++group) {
            unsigned h=widths[(n/2+group)%4], b=bs[(n/8+group)%7];
            unsigned grid=run(n,b,h,2+4*group);
            unsigned fast=run(n,b,h,9+2*group);
            assert(grid==fast);
            unsigned wheel=run(n,b,h,1+4*group);
            unsigned p_wheel=run(n,b,h,8+2*group);
            if (h==4) assert(wheel==p_wheel);
        }
    /* 23 and 691 match exactly the same four cells, with opposite signs. */
    for (unsigned i=0;i<2;++i) {
        unsigned mode=i ? 9 : 2;
        assert(direct(15893,2,4,mode).possibilities==SIGNS);
        assert(run(15893,2,4,mode)==3);
    }
    /* A polynomial row crosses 128 baby terms, and blocks cross 128 rows. */
    for (unsigned mode=8;mode<=11;++mode) run(15893,2,256,mode);
    uint64_t factor[][2]={{UINT64_C(0x27003add523bd),UINT64_C(0x27003add523fd)},
                          {UINT64_C(0xc612060c95d55),UINT64_C(0xd99b6ef5c77e9)}};
    unsigned wide=0;
    for (unsigned i=0;i<2;++i) for (unsigned group=0;group<2;++group) {
        ShiftWord n=(ShiftWord)factor[i][0]*factor[i][1];
        for (unsigned h=4;h<=128;h*=2) {
            ShiftStats s,t;
            ShiftWord x=shift_split(n,64,h,2+4*group,&s);
            ShiftWord y=shift_split(n,64,h,9+2*group,&t);
            assert(s.stage==t.stage && (!x)==(!y));
            assert(!x || x==factor[i][0] || x==factor[i][1]);
            assert(!y || y==factor[i][0] || y==factor[i][1]);
            ++wide;
        }
    }
    assert(saturations && recovered && squares && square_only && sign_only>=2);
    printf("small_native_decisions=%" PRIu64 " misses=%" PRIu64 " stage1=%" PRIu64
           " wheel=%" PRIu64 " grid=%" PRIu64 " saturated=%" PRIu64
           " localized=%" PRIu64 " square_recovery=%" PRIu64 " sign_only=%" PRIu64
           " square_only=%" PRIu64 " wide_grid_pairs=%u\n",decisions,hits[0],hits[1],hits[2],hits[3],
           saturations,recovered,squares,sign_only,square_only,wide);
}
