#include "crt.h"
#include <math.h>
#include <stdlib.h>
#include <string.h>

enum { MAX_RES=256, PARTS=4, GROUPS=4, LIST=4096, WORDS=(46189+63)/64 };
typedef struct { unsigned count; uint16_t *value; } LocalList;
typedef struct {
    unsigned m,classes,rep[4],class_id[MAX_RES],scale[MAX_RES];
    LocalList rows[MAX_RES];
} Local;
typedef struct { unsigned count; uint32_t *value; } Template;
typedef struct {
    unsigned parts,m,weight[PARTS],templates;
    uint64_t reciprocal;
    Local *part[PARTS];
    Template *orbit;
} Group;
static Local locals[9];
static Group groups[GROUPS];
typedef struct {
    unsigned m,words,inv,step;
    uint64_t reciprocal,*rows;
} Period;
static Period periods[2][2];
static size_t shared;
enum { EXT_MODULUS=23*29 };
static Period extra_period[2];
static size_t extra_bytes;

static unsigned gcd_u(unsigned x,unsigned y)
{
    while (y) { unsigned t=x%y; x=y; y=t; }
    return x;
}

static unsigned inverse(unsigned x,unsigned m)
{
    int a=(int)m,b=(int)(x%m),r=0,s=1;
    while (b) {
        int q=a/b,t=a-q*b,u=r-q*s;
        a=b; b=t; r=s; s=u;
    }
    if (a!=1) abort();
    return (unsigned)(r<0 ? r+(int)m : r);
}

static void *shared_array(size_t count,size_t width)
{
    void *p=calloc(count,width);
    if (!p) abort();
    shared+=count*width;
    return p;
}

static void local_init(Local *l,unsigned m)
{
    unsigned inv[MAX_RES]={0};
    l->m=m;
    for (unsigned x=1;x<m;++x)
        if (gcd_u(x,m)==1) inv[x]=inverse(x,m);
    for (unsigned n=1;n<m;++n) if (inv[n]) {
        unsigned char seen[MAX_RES]={0};
        for (unsigned x=1;x<m;++x) if (inv[x])
            seen[(x+n*inv[x])%m]=1;
        LocalList *list=l->rows+n;
        for (unsigned i=0;i<m;++i) list->count+=seen[i];
        list->value=shared_array(list->count,sizeof(*list->value));
        unsigned j=0;
        for (unsigned i=0;i<m;++i) if (seen[i]) list->value[j++]=(uint16_t)i;
        if (!l->scale[n]) {
            unsigned t=l->classes++;
            if (t>=4) abort();
            l->rep[t]=n;
            for (unsigned c=1;c<m;++c) if (inv[c]) {
                unsigned target=(n*c*c)%m;
                l->class_id[target]=t;
                l->scale[target]=c;
            }
        }
    }
}

/* Each residue from the new local factor is added with its CRT idempotent. */
static unsigned combine(const Group *g,const unsigned r[],uint32_t out[LIST])
{
    unsigned n=1;
    out[0]=0;
    for (unsigned j=0;j<g->parts;++j) {
        const LocalList *list=&g->part[j]->rows[r[j]];
        unsigned add[MAX_RES];
        if (!list->count || n>LIST/list->count) abort();
        for (unsigned i=0;i<list->count;++i) add[i]=list->value[i]*g->weight[j]%g->m;
        for (unsigned i=n;i>0;--i) {
            unsigned old=out[i-1];
            for (unsigned t=0;t<list->count;++t) {
                unsigned x=old+add[t];
                out[(i-1)*list->count+t]=x>=g->m ? x-g->m : x;
            }
        }
        n*=list->count;
    }
    return n;
}

static void group_init(Group *g,const unsigned *ids,unsigned count)
{
    g->parts=count; g->m=1; g->templates=1;
    for (unsigned j=0;j<count;++j) {
        Local *l=locals+ids[j];
        g->part[j]=l; g->m*=l->m; g->templates*=l->classes;
    }
    g->reciprocal=UINT64_MAX/g->m;
    for (unsigned j=0;j<count;++j) {
        unsigned m=g->part[j]->m, q=g->m/m;
        g->weight[j]=q*inverse(q,m);
    }
    g->orbit=shared_array(g->templates,sizeof(*g->orbit));
    for (unsigned t=0;t<g->templates;++t) {
        unsigned code=t,r[PARTS];
        for (unsigned j=0;j<count;++j) {
            const Local *l=g->part[j];
            r[j]=l->rep[code%l->classes];
            code/=l->classes;
        }
        uint32_t values[LIST];
        unsigned len=combine(g,r,values);
        Template *tmp=g->orbit+t;
        tmp->count=len;
        tmp->value=shared_array(len,sizeof(*tmp->value));
        memcpy(tmp->value,values,len*sizeof(*values));
    }
}

/* For a fixed left step W, store j with W*j in the local trace set.
   A second copy of the first 63 bits makes every 64-position slice readable
   with two ordinary words. Small periods may repeat several times. */
static inline __attribute__((always_inline))
void period_build(Period *table,unsigned modulus,unsigned stride,unsigned capacity,size_t *bytes)
{
    unsigned m=modulus;
    table->m=m; table->inv=inverse(stride,m); table->step=64%m;
    table->words=(m+63+63)/64+1;
    table->reciprocal=UINT64_MAX/m;
    size_t cells=(size_t)m*table->words;
    table->rows=calloc(cells,sizeof(uint64_t));
    if (!table->rows || m>capacity) abort();
    *bytes+=cells*sizeof(uint64_t);
    unsigned inverses[capacity];
    unsigned char hits[capacity];
    for (unsigned x=1;x<m;++x) inverses[x]=gcd_u(x,m)==1 ? inverse(x,m) : 0;
    for (unsigned n=1;n<m;++n) if (inverses[n]) {
        memset(hits,0,capacity);
        for (unsigned x=1;x<m;++x) if (inverses[x]) {
            unsigned s=(x+n*inverses[x])%m;
            hits[s*table->inv%m]=1;
        }
        uint64_t *bits=table->rows+(size_t)n*table->words;
        for (unsigned i=0;i<m+63;++i)
            if (hits[i%m]) bits[i/64]|=UINT64_C(1)<<(i%64);
    }
}

static void period_init(Period *table,unsigned modulus,unsigned stride)
{
    period_build(table,modulus,stride,323,&shared);
}

size_t crt_init(void)
{
    if (shared) return shared;
    shared=sizeof(locals)+sizeof(groups)+sizeof(periods)+sizeof(shared);
    static const unsigned ms[]={64,256,9,5,7,11,13,17,19};
    for (unsigned i=0;i<9;++i) local_init(locals+i,ms[i]);
    static const unsigned w0[]={0,2,3},v0[]={4,5,6};
    static const unsigned w1[]={1,2,3,4},v1[]={5,6,7,8};
    group_init(groups,w0,3); group_init(groups+1,v0,3);
    group_init(groups+2,w1,4); group_init(groups+3,v1,4);
    period_init(&periods[0][0],7*11,groups[0].m);
    period_init(&periods[0][1],13,groups[0].m);
    period_init(&periods[1][0],11*13,groups[2].m);
    period_init(&periods[1][1],17*19,groups[2].m);
    return shared;
}

size_t crt_extended_init(void)
{
    if (!shared) abort();
    if (!extra_bytes) {
        extra_bytes=sizeof(extra_period)+sizeof(extra_bytes);
        for (unsigned i=0;i<2;++i)
            period_build(extra_period+i,EXT_MODULUS,groups[2*i].m,EXT_MODULUS,&extra_bytes);
    }
    return extra_bytes;
}

void crt_clear(void)
{
    for (unsigned i=0;i<GROUPS;++i) {
        Group *g=groups+i;
        for (unsigned t=0;t<g->templates;++t) free(g->orbit[t].value);
        free(g->orbit);
    }
    for (unsigned i=0;i<9;++i)
        for (unsigned r=0;r<locals[i].m;++r) free(locals[i].rows[r].value);
    for (unsigned i=0;i<2;++i) for (unsigned j=0;j<2;++j) free(periods[i][j].rows);
    memset(locals,0,sizeof(locals));
    memset(groups,0,sizeof(groups));
    memset(periods,0,sizeof(periods));
    shared=0;
    for (unsigned i=0;i<2;++i) free(extra_period[i].rows);
    memset(extra_period,0,sizeof(extra_period));
    extra_bytes=0;
}

static unsigned mod_group(uint64_t v,const Group *g)
{
    uint64_t q=(uint64_t)(((CrtWord)v*g->reciprocal)>>64);
    uint64_t rem=v-q*g->m;
    return (unsigned)(rem>=g->m ? rem-g->m : rem);
}

/* CRT is a ring isomorphism. Multiplication by a square-root scale c on
   units takes x+U/x to cx+(c²U)/(cx), so scales a whole template exactly. */
static unsigned materialize(const Group *g,unsigned n,unsigned normalize,int orbit,uint32_t out[LIST])
{
    unsigned r[PARTS],code=0,radix=1;
    uint64_t scale=0;
    for (unsigned j=0;j<g->parts;++j) {
        const Local *l=g->part[j];
        r[j]=n%l->m;
        if (orbit) {
            code+=radix*l->class_id[r[j]];
            radix*=l->classes;
            scale+=(uint64_t)l->scale[r[j]]*g->weight[j];
        }
    }
    if (orbit) {
        const Template *t=g->orbit+code;
        unsigned c=mod_group(scale*normalize,g);
        for (unsigned j=0;j<t->count;++j)
            out[j]=mod_group((uint64_t)c*t->value[j],g);
        return t->count;
    }
    unsigned len=combine(g,r,out);
    if (normalize!=1) for (unsigned j=0;j<len;++j)
        out[j]=mod_group((uint64_t)normalize*out[j],g);
    return len;
}

static uint64_t floor_root(CrtWord v)
{
    uint64_t s=(uint64_t)sqrt((double)v);
    while ((CrtWord)s*s>v) --s;
    while ((CrtWord)(s+1)*(s+1)<=v) ++s;
    return s;
}

typedef struct {
    CrtWord n,d;
    uint64_t start;
    CrtStats *stats;
} Scan;

static CrtWord inspect(Scan *s,unsigned offset)
{
    uint64_t a=s->start+offset;
    CrtWord delta=(CrtWord)a*a-s->d;
    ++s->stats->candidates;
    /* All candidates have already passed the full local trace tests. */
    ++s->stats->roots;
    uint64_t y=floor_root(delta);
    if ((CrtWord)y*y!=delta || ((a-y)&1)) return 0;
    uint64_t p=(a-y)/2;
    if (p<=1 || p>=s->n) return 0;
    if ((CrtWord)p*((a+y)/2)!=s->n) abort();
    s->stats->offset=offset;
    return p;
}

static void sort16(uint32_t *items,unsigned n)
{
    uint32_t temp[LIST];
    for (unsigned pass=0;pass<2;++pass) {
        unsigned pos[256]={0};
        uint32_t *src=pass ? temp : items, *dst=pass ? items : temp;
        for (unsigned i=0;i<n;++i) ++pos[(src[i]>>(8*pass))&255];
        unsigned index=0;
        for (unsigned i=0;i<256;++i) { unsigned c=pos[i]; pos[i]=index; index+=c; }
        for (unsigned i=0;i<n;++i) dst[pos[(src[i]>>(8*pass))&255]++]=src[i];
    }
}

typedef struct { uint64_t word[WORDS],summary[(WORDS+63)/64]; } Bits;

static CrtWord interval(Scan *s,const uint32_t *list,unsigned count,const Bits *bits,
                        unsigned a,unsigned b,unsigned offset,unsigned stride)
{
    if (b<=a) return 0;
    ++s->stats->intervals;
    if (!bits) {
        unsigned lo=0,hi=count;
        while (lo<hi) {
            unsigned mid=lo+(hi-lo)/2;
            if (list[mid]<a) lo=mid+1; else hi=mid;
        }
        for (unsigned i=lo;i<count && list[i]<b;++i) {
            CrtWord d=inspect(s,offset+(list[i]-a)*stride);
            if (d) return d;
        }
    } else {
        unsigned first=a/64,last=(b-1)/64;
        for (unsigned section=first/64;section<=last/64;++section) {
            uint64_t used=bits->summary[section];
            if (section==first/64) used&=UINT64_MAX<<(first%64);
            if (section==last/64) used&=UINT64_MAX>>(63-last%64);
            while (used) {
                unsigned w=64*section+(unsigned)__builtin_ctzll(used);
                used&=used-1;
                uint64_t vals=bits->word[w];
                if (w==first) vals&=UINT64_MAX<<(a%64);
                if (w==last) vals&=UINT64_MAX>>(63-(b-1)%64);
                while (vals) {
                    unsigned value=64*w+(unsigned)__builtin_ctzll(vals);
                    vals&=vals-1;
                    CrtWord d=inspect(s,offset+(value-a)*stride);
                    if (d) return d;
                }
            }
        }
    }
    return 0;
}

static inline unsigned period_mod(uint64_t x,const Period *p)
{
    uint64_t q=(uint64_t)(((CrtWord)x*p->reciprocal)>>64);
    unsigned r=(unsigned)(x-q*p->m);
    return r>=p->m ? r-p->m : r;
}

static inline uint64_t slice(const uint64_t *bits,unsigned phase)
{
    unsigned w=phase/64,shift=phase%64;
    uint64_t x=bits[w]>>shift;
    if (shift) x|=bits[w+1]<<(64-shift);
    return x;
}

/* Both callers provide a constant choice of whether the third mask exists. */
static inline __attribute__((always_inline))
CrtWord periodic_search(Scan *s,const Group *w,const Period table[2],
                        const uint32_t *left,unsigned nl,unsigned nv,unsigned terms,
                        const Period *extra,unsigned residue)
{
    const Period *p=table,*q=table+1;
    const uint64_t *bp=p->rows+(size_t)(nv%p->m)*p->words;
    const uint64_t *bq=q->rows+(size_t)(nv%q->m)*q->words;
    const uint64_t *br=extra ? extra->rows+(size_t)residue*extra->words : NULL;
    unsigned origin=(unsigned)(s->start%w->m);
    unsigned op=(unsigned)(s->start%p->m),oq=(unsigned)(s->start%q->m);
    unsigned initial_r=extra ? (unsigned)(s->start%EXT_MODULUS) : 0;
    for (unsigned i=0;i<nl;++i) {
        unsigned off=left[i]+w->m-origin;
        if (off>=w->m) off-=w->m;
        if (off>=terms) continue;
        unsigned a=period_mod((uint64_t)(op+off)*p->inv,p);
        unsigned b=period_mod((uint64_t)(oq+off)*q->inv,q);
        unsigned c=extra ? period_mod((uint64_t)(initial_r+off)*extra->inv,extra) : 0;
        unsigned len=1+(terms-1-off)/w->m;
        for (;;) {
            ++s->stats->intervals;
            uint64_t mask=slice(bp,a)&slice(bq,b);
            if (extra) mask&=slice(br,c);
            if (len<64) mask&=(UINT64_C(1)<<len)-1;
            while (mask) {
                unsigned j=(unsigned)__builtin_ctzll(mask);
                mask&=mask-1;
                CrtWord d=inspect(s,off+j*w->m);
                if (d) return d;
            }
            if (len<=64) break;
            len-=64; off+=64*w->m;
            a+=p->step; if (a>=p->m) a-=p->m;
            b+=q->step; if (b>=q->m) b-=q->m;
            if (extra) {
                c+=extra->step;
                if (c>=EXT_MODULUS) c-=EXT_MODULUS;
            }
        }
    }
    return 0;
}

CrtWord crt_split(CrtWord n,uint32_t terms,unsigned method,CrtStats *stats)
{
    if (!shared || n<=1 || n>>104 || !terms || terms>(1u<<27) || method>5
        || (method==5 && !extra_bytes)) abort();
    CrtStats scratch={0};
    if (!stats) stats=&scratch;
    *stats=(CrtStats){.offset=UINT32_MAX};
    if (!(n&1)) return n==2 ? 0 : 2;
    Group *w=groups+(terms<=65536 ? 0 : 2), *v=w+1;
    unsigned nw=(unsigned)(n%w->m),nv=(unsigned)(n%v->m);
    unsigned dw=gcd_u(nw,w->m),dv=gcd_u(nv,v->m);
    if (dw!=1 || dv!=1) {
        unsigned common=dw!=1 ? dw : dv;
        for (unsigned j=2;j<=common;++j) if (common%j==0 && j<n) return j;
        return 0;
    }
    unsigned nr_extra=0;
    if (method==5) {
        nr_extra=(unsigned)(n%EXT_MODULUS);
        if (nr_extra%23==0) return n==23 ? 0 : 23;
        if (nr_extra%29==0) return n==29 ? 0 : 29;
    }
    Scan scan={n,n*4,1+floor_root(4*n-1),stats};
    uint32_t left[LIST],right[LIST];
    unsigned nl=materialize(w,nw,1,method>=2,left);
    stats->left=nl;
    unsigned size=terms<=65536 ? 0 : 1;
    if (method==4) return periodic_search(&scan,w,periods[size],left,nl,nv,terms,NULL,0);
    if (method==5) return periodic_search(&scan,w,periods[size],left,nl,nv,terms,extra_period+size,nr_extra);
    unsigned inv=inverse(w->m,v->m);
    unsigned nr=materialize(v,nv,inv,method>=2,right);
    stats->right=nr;
    Bits table;
    int indexed=method&1;
    if (indexed) {
        memset(&table,0,sizeof(table));
        for (unsigned j=0;j<nr;++j) {
            unsigned slot=right[j]/64;
            table.word[slot]|=UINT64_C(1)<<(right[j]%64);
            table.summary[slot/64]|=UINT64_C(1)<<(slot%64);
        }
    } else sort16(right,nr);
    unsigned origin=(unsigned)(scan.start%w->m);
    unsigned vm=(unsigned)(scan.start%v->m);
    for (unsigned j=0;j<nl;++j) {
        unsigned offset=left[j]+w->m-origin;
        if (offset>=w->m) offset-=w->m;
        if (offset>=terms) continue;
        unsigned t=mod_group((uint64_t)(vm+offset)*inv,v);
        unsigned len=1+(terms-1-offset)/w->m;
        while (len) {
            unsigned run=len<v->m-t ? len : v->m-t;
            CrtWord d=interval(&scan,right,nr,indexed ? &table : NULL,t,t+run,offset,w->m);
            if (d) return d;
            len-=run;
            if (len) offset+=w->m*run;
            t=0;
        }
    }
    return 0;
}
