#include "fused.h"
#include <math.h>
#include <stdlib.h>
#include <string.h>

enum { MAX_BASE=1088, MAX_WORDS=(MAX_BASE+1+63)/64, LP_LIMIT=1u<<20 };
typedef FusedWord Wide;
typedef struct { Wide x,y; } Pair;
typedef struct { Wide mont; uint64_t inverse,limit; unsigned p; } Prime;
typedef struct { unsigned key,index; } Key;

static struct {
    Wide n,one,r2;
    uint64_t nprime;
    unsigned count,words,two,rank,steps,seed_rows,sieve_rows;
    unsigned anchors,anchor_cap,key_cap;
    size_t peak_bytes;
    Prime *primes;
    uint8_t *occupied;
    Pair *original,*anchor;
    uint64_t *matrix,*anchor_mask;
    Key *keys;
} state;

static void *allocate(size_t n,size_t width)
{
    void *p=calloc(n,width);
    if (!p) abort();
    return p;
}

static Wide add(Wide x,Wide y)
{
    Wide z=x+y;
    return z>=state.n ? z-state.n : z;
}

static Wide mont(Wide x,Wide y)
{
    Wide t=0;
    uint64_t xl=(uint64_t)x,nl=(uint64_t)state.n,nh=(uint64_t)(state.n>>64);
    for (unsigned j=0;j<2;++j) {
        uint64_t limb=(uint64_t)y;
        Wide low=(Wide)xl*limb+(uint64_t)t;
        Wide high=(x>>64)*limb+(low>>64)+(t>>64);
        uint64_t m=(uint64_t)low*state.nprime;
        t=high+(Wide)m*nh+(((Wide)m*nl+(uint64_t)low)>>64);
        y>>=64;
    }
    return t>=state.n ? t-state.n : t;
}

static Wide encode(Wide x)
{
    return mont(x<state.n ? x : x%state.n,state.r2);
}

static Wide proper(Wide x)
{
    Wide n=state.n;
    while (x) {
        Wide r=n%x;
        n=x;
        x=r;
    }
    return n>1 && n<state.n ? n : 0;
}

static uint64_t inverse64(uint64_t p)
{
    uint64_t x=1;
    for (unsigned j=0;j<6;++j) x*=2-p*x;
    return x;
}

static uint64_t *matrix(unsigned set,unsigned row)
{
    return state.matrix+((size_t)set*(state.count+1)+row)*state.words;
}

static void bits_xor(uint64_t *to,const uint64_t *from)
{
    for (unsigned w=0;w<state.words;++w) to[w]^=from[w];
}

/* Two copies of an odd-exponent p move into the right square root.
   Duplicate signs square to +1. */
static void join(Pair *a,uint64_t *mask,const Pair *b,const uint64_t *other)
{
    a->x=mont(a->x,b->x);
    a->y=mont(a->y,b->y);
    for (unsigned w=0;w<state.words;++w) {
        uint64_t common=mask[w]&other[w];
        mask[w]^=other[w];
        while (common) {
            unsigned i=64*w+(unsigned)__builtin_ctzll(common);
            if (i<state.count) a->y=mont(a->y,state.primes[i].mont);
            common&=common-1;
        }
    }
}

static size_t fixed_bytes(void)
{
    size_t cols=state.count+1;
    return sizeof(state)+state.count*sizeof(Prime)+cols*sizeof(uint8_t)+cols*sizeof(Pair)
           +3*cols*state.words*sizeof(uint64_t);
}

static void memory_peak(size_t transient)
{
    size_t amount=fixed_bytes()+state.key_cap*sizeof(Key)
                 +(size_t)state.anchor_cap*(sizeof(Pair)+state.words*sizeof(uint64_t))+transient;
    if (amount>state.peak_bytes) state.peak_bytes=amount;
}

static Key *key_slot(Key *table,unsigned cap,unsigned key)
{
    uint32_t h=key;
    h ^= h>>16; h*=UINT32_C(0x7feb352d); h^=h>>15;
    unsigned j=h&(cap-1);
    while (table[j].key && table[j].key!=key) j=(j+1)&(cap-1);
    return table+j;
}

static void resize_anchors(void)
{
    unsigned old=state.anchor_cap, cap=old ? old*2 : 32;
    Key *table=allocate(2*cap,sizeof(Key));
    for (unsigned i=0;i<state.key_cap;++i)
        if (state.keys[i].key) *key_slot(table,2*cap,state.keys[i].key)=state.keys[i];
    Pair *pairs=allocate(cap,sizeof(Pair));
    uint64_t *masks=allocate((size_t)cap*state.words,sizeof(uint64_t));
    if (old) {
        memcpy(pairs,state.anchor,state.anchors*sizeof(Pair));
        memcpy(masks,state.anchor_mask,(size_t)state.anchors*state.words*sizeof(uint64_t));
    }
    size_t released=state.key_cap*sizeof(Key)+(size_t)old*(sizeof(Pair)+state.words*sizeof(uint64_t));
    free(state.keys); free(state.anchor); free(state.anchor_mask);
    state.keys=table; state.anchor=pairs; state.anchor_mask=masks;
    state.key_cap=2*cap; state.anchor_cap=cap;
    memory_peak(released);
}

static int match(unsigned key,Pair *row,uint64_t *mask)
{
    if (!state.anchor_cap) resize_anchors();
    Key *slot=key_slot(state.keys,state.key_cap,key);
    if (slot->key) {
        unsigned j=slot->index;
        join(row,mask,state.anchor+j,state.anchor_mask+(size_t)j*state.words);
        row->y=mont(row->y,encode(key));
        return 1;
    }
    if (state.anchors==state.anchor_cap) {
        resize_anchors();
        slot=key_slot(state.keys,state.key_cap,key);
    }
    unsigned j=state.anchors++;
    *slot=(Key){key,j};
    state.anchor[j]=*row;
    memcpy(state.anchor_mask+(size_t)j*state.words,mask,state.words*sizeof(uint64_t));
    return 0;
}

/* Eliminate just the parities and their provenance. Costly modular products
   enter only when matching a partial or reconstructing an actual dependency.
   Original slots are assigned solely to independent rows, so provenance has
   at most one bit per base prime plus the sign column. */
static Wide insert(Pair row,uint64_t *input,unsigned residual)
{
    if (residual>1 && !match(residual,&row,input)) return 0;
    uint64_t mask[MAX_WORDS],span[MAX_WORDS]={0};
    size_t bytes=state.words*sizeof(uint64_t);
    memcpy(mask,input,bytes);
    for (unsigned w=0;w<state.words;++w) {
        while (mask[w]) {
            unsigned j=64*w+(unsigned)__builtin_ctzll(mask[w]);
            if (!state.occupied[j]) {
                unsigned r=state.rank++;
                state.original[r]=row;
                memcpy(matrix(2,r),input,bytes);
                span[r/64]|=UINT64_C(1)<<(r%64);
                memcpy(matrix(1,j),span,bytes);
                memcpy(matrix(0,j),mask,bytes);
                state.occupied[j]=1;
                return 0;
            }
            const uint64_t *pivot=matrix(0,j);
            for (unsigned h=w;h<state.words;++h) mask[h]^=pivot[h];
            bits_xor(span,matrix(1,j));
        }
    }
    for (unsigned w=0;w<state.words;++w) {
        uint64_t bits=span[w];
        while (bits) {
            unsigned j=64*w+(unsigned)__builtin_ctzll(bits);
            join(&row,input,state.original+j,matrix(2,j));
            bits&=bits-1;
        }
        /* Later joins can affect every word; check only after all have run. */
    }
    for (unsigned w=0;w<state.words;++w) if (input[w]) abort();
    if (mont(row.x,row.x)!=mont(row.y,row.y)) abort();
    Wide d=proper(row.x>=row.y ? row.x-row.y : row.y-row.x);
    return d ? d : proper(row.x+row.y);
}

static uint64_t root_floor(Wide d)
{
    uint64_t s=(uint64_t)sqrt((double)d);
    while ((Wide)s*s>d) --s;
    while ((Wide)(s+1)*(s+1)<=d) ++s;
    return s;
}

static Wide next_root(Wide current,Wide previous,uint64_t a)
{
    if (a==1) return add(current,previous);
    if (a==2) return add(add(current,current),previous);
    if (a<(1u<<24)) return (current*a+previous)%state.n;
    return add(mont(current,encode(a)),previous);
}

static Wide seed_row(unsigned step,Wide x,uint64_t value)
{
    uint64_t residual=value, square=1, mask[MAX_WORDS]={0};
    if (step&1) mask[state.count/64]|=UINT64_C(1)<<(state.count%64);
    unsigned e=(unsigned)__builtin_ctzll(residual);
    residual>>=e;
    if (e&1) mask[state.two/64]|=UINT64_C(1)<<(state.two%64);
    square<<=e/2;
    for (unsigned j=0;j<state.count && residual>1;++j) {
        const Prime *p=state.primes+j;
        if (j==state.two) continue;
        uint64_t div=residual*p->inverse;
        if (div>p->limit) continue;
        unsigned count=0;
        do {
            ++count;
            residual=div;
            div=residual*p->inverse;
        } while (div<=p->limit);
        if (count&1) mask[j/64]|=UINT64_C(1)<<(j%64);
        for (unsigned z=1;z<count;z+=2) square*=p->p;
    }
    if (residual>=LP_LIMIT) return 0;
    ++state.seed_rows;
#ifdef FUSED_SEED_TRACE
    fused_seed_observe(step,x,step&1,value,(unsigned)residual);
#endif
    Pair row={encode(x),encode(square)};
    return insert(row,mask,(unsigned)residual);
}

FusedWord fused_begin(FusedWord n,unsigned k,const unsigned *primes,unsigned count,
                      unsigned cap,unsigned half)
{
    fused_end();
    if (n<3 || !(n&1) || n>>104 || !k || k>255 || !count || count>MAX_BASE
        || cap>65536 || half>1 || (half && (k*n&3)!=1)) abort();
    state.n=n; state.count=count; state.words=(count+1+63)/64;
    state.primes=allocate(count,sizeof(Prime));
    state.occupied=allocate(count+1,sizeof(uint8_t));
    state.original=allocate(count+1,sizeof(Pair));
    state.matrix=allocate((size_t)3*(count+1)*state.words,sizeof(uint64_t));
    memory_peak(0);
    state.nprime=-inverse64((uint64_t)n);
    state.one=((Wide)0-n)%n;
    state.r2=state.one;
    for (unsigned j=0;j<128;++j) state.r2=add(state.r2,state.r2);
    state.two=count;
    for (unsigned j=0;j<count;++j) {
        unsigned p=primes[j];
        if (p<2 || p>65535 || (p!=2 && !(p&1))) abort();
        if (p==2) state.two=j;
        state.primes[j]=(Prime){encode(p),cap && p!=2 ? inverse64(p) : 0,
                                cap ? UINT64_MAX/p : 0,p};
    }
    if (state.two==count) abort();
    if (!cap) return 0;
    Wide d=n*k;
    uint64_t s=root_floor(d), unit=1+half;
    uint64_t p=((s+half)/unit)*unit-half, old_q=unit;
    if ((Wide)s*s==d) return proper(s);
    uint64_t q=(uint64_t)((d-(Wide)p*p)/unit);
    Wide x=p%n, old_x=1;
    if (half) x=(x+(x&1 ? n : 0))/2;
    for (unsigned step=1;step<=cap;++step) {
        state.steps=step;
        Wide factor=seed_row(step,x,q/unit);
        if (factor || step==cap) return factor;
        uint64_t a=(s+p)/q, next=a*q-p;
        uint64_t next_q= p>=next ? old_q+a*(p-next) : old_q-a*(next-p);
        Wide u=next_root(x,old_x,a);
        old_q=q; q=next_q; p=next; old_x=x; x=u;
    }
    return 0;
}

FusedWord fused_row(FusedWord x,unsigned negative,const unsigned *indices,
                    unsigned count,unsigned residual)
{
    if (!state.n || negative>1 || !residual || residual>=LP_LIMIT) abort();
    ++state.sieve_rows;
    uint64_t mask[MAX_WORDS]={0};
    if (negative) mask[state.count/64]|=UINT64_C(1)<<(state.count%64);
    Pair row={encode(x),state.one};
    for (unsigned j=0;j<count;++j) {
        unsigned z=indices[j];
        if (z>=state.count) abort();
        uint64_t bit=UINT64_C(1)<<(z%64);
        if (mask[z/64]&bit) row.y=mont(row.y,state.primes[z].mont);
        mask[z/64]^=bit;
    }
    return insert(row,mask,residual);
}

void fused_end(void)
{
    free(state.primes); free(state.occupied); free(state.original); free(state.matrix);
    free(state.keys); free(state.anchor); free(state.anchor_mask);
    memset(&state,0,sizeof(state));
}

unsigned fused_seed_steps(void) { return state.steps; }
unsigned fused_seed_rows(void) { return state.seed_rows; }
unsigned fused_sieve_rows(void) { return state.sieve_rows; }
size_t fused_workspace_bytes(void) { return state.peak_bytes; }
