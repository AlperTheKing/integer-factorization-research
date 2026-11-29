#include "cube.h"
#include "strong.h"
#include "wordform.h"
#include <stdlib.h>

enum { MAX_W = 8, SIDE = 2*MAX_W+1, BUCKETS = 512 };
typedef struct { uint64_t a; int64_t b; int next; } Entry;

static WfForm mul(const WfForm *x,const WfForm *y,FsCubeStats *s)
{
    WfForm z;
    wordform_compose(&z,x,y);
    ++s->compositions;
    return z;
}

static WfForm inv(WfForm x)
{
    if (x.a!=x.c && x.b!=(int64_t)x.a) x.b=-x.b;
    return x;
}

static void fill(WfForm a[SIDE],WfForm identity,WfForm x,unsigned w,FsCubeStats *s)
{
    a[w]=identity;
    for (unsigned i=1; i<=w; ++i) {
        a[w+i]=i==1 ? x : mul(&a[w+i-1],&x,s);
        a[w-i]=inv(a[w+i]);
    }
}

static unsigned bucket(WfForm x)
{
    uint64_t u=x.a*UINT64_C(0x9e3779b97f4a7c15) + (uint64_t)x.b*UINT64_C(0xbf58476d1ce4e5b9);
    return (unsigned)(u>>(64-9));
}

static FsWord lift(FsWord n,WfForm x,FsCubeStats *s)
{
    ++s->lifts;
    for (unsigned i=0; i<64; ++i) {
        if (x.a==1) return 0;
        if (!x.b || x.a==x.c || x.b==(int64_t)x.a)
            return fs_ambiguous_divisor(n,x.a,x.b,x.c);
        wordform_square(&x,&x);
        ++s->squares;
    }
    if (x.a!=1) abort();  /* equality in the projected group was exact */
    return 0;
}

FsWord fs_cube(FsWord n,unsigned k,unsigned bound,unsigned w,FsCubeStats *s)
{
    if (!w || w>MAX_W || (bound!=32 && bound!=128 && bound!=512)) abort();
    FsCubeStats discard;
    if (!s) s=&discard;
    *s=(FsCubeStats){0};
    WfForm original[4][SIDE],proj[4][SIDE],id;
    fmpz_t d;
    qfb_t seed;
    fmpz_init(d);
    qfb_init(seed);
    FsWord factor=0;
    for (unsigned i=0; i<4; ++i) {
        unsigned prime=0;
        factor=fs_generator(n,k,i,d,seed,&prime);
        if (factor) s->direct=1;
        if (factor || !prime) break;
        WfForm g;
        wordform_import(&g,seed);
        if (!i) {
            qfb_principal_form(seed,d);
            wordform_import(&id,seed);
        }
        FsStats power={0};
        g=fs_word_odd_lcm(g,bound,&power);
        s->squares+=power.squares;
        s->compositions+=power.compositions;
        fill(original[i],id,g,w,s);
        for (unsigned j=0; j<64 && g.a!=1; ++j) {
            wordform_square(&g,&g);
            ++s->squares;
        }
        fill(proj[i],id,g,w,s);
        if (i==3) goto search;
    }
    goto done;
search:;
    int head[BUCKETS];
    for (unsigned i=0; i<BUCKETS; ++i) head[i]=-1;
    Entry entries[SIDE*SIDE];
    int side=2*(int)w+1;
    for (int i=0; i<side; ++i) for (int j=0; j<side; ++j) {
        WfForm x=mul(&proj[0][i],&proj[1][j],s);
        unsigned h=bucket(x);
        int index=i*side+j;
        entries[index]=(Entry){x.a,x.b,head[h]};
        head[h]=index;
    }
    for (int i=0; i<side; ++i) for (int j=0; j<side; ++j) {
        WfForm x=mul(&proj[2][i],&proj[3][j],s);
        for (int t=head[bucket(x)]; t>=0; t=entries[t].next) {
            if (x.a!=entries[t].a || x.b!=entries[t].b) continue;
            int l=t/side,r=t%side;
            int coef[]={l-(int)w,r-(int)w,(int)w-i,(int)w-j};
            unsigned first=0;
            while (first<4 && coef[first]==0) ++first;
            if (first==4 || coef[first]<0) continue;
            ++s->collisions;
            WfForm left=mul(&original[0][l],&original[1][r],s);
            WfForm right=inv(mul(&original[2][i],&original[3][j],s));
            factor=lift(n,mul(&left,&right,s),s);
            if (factor) {
                for (unsigned z=0; z<4; ++z) s->coefficients[z]=coef[z];
                goto done;
            }
        }
    }
done:
    qfb_clear(seed);
    fmpz_clear(d);
    if (factor && (factor<=1 || factor>=n || n%factor)) abort();
    return factor;
}
