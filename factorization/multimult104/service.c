#include "service.h"
#include <stdlib.h>
#include <string.h>

enum { MAX_COLUMNS=1088, MAX_PRIME=65536, ROW_LIMIT=256 };
typedef FusedWord Wide;
typedef struct {
    Wide root;
    uint32_t residual,start;
    uint16_t count;
    uint8_t negative,rank;
} SavedRow;

static struct {
    uint16_t column[MAX_PRIME],local[MAX_COLUMNS];
    unsigned primes[MAX_COLUMNS],nprimes,nlocal,top,prefix,shared,enabled,skip;
    size_t rows,nindices,row_cap,index_cap;
    uint16_t *indices;
    SavedRow *saved;
    Wide n;
} s;
unsigned mm_rank=1,mm_count,mm_limit;
unsigned fb_enabled,fb_attempts,fb_polys,fb_k;
Wide fb_divisor;
MMStats mm_stats;
int sr_kmpqs1_run(void *,mpz_t,size_t,mpz_t **);
int sr_kmpqs3_run(void *,mpz_t,size_t,mpz_t **);
#ifdef MM_AUDIT
#define ACCOUNT(x) do { x; } while(0)
#else
#define ACCOUNT(x) ((void)0)
#endif

size_t mm_plan_bytes(void) { return sizeof(s); }

static void memory(size_t extra)
{
    ACCOUNT(size_t bytes=s.row_cap*sizeof(SavedRow)+s.index_cap*sizeof(uint16_t)
                         +fused_workspace_bytes()+extra;
            if (bytes>mm_stats.workspace) mm_stats.workspace=bytes);
    (void)extra;
}

static void reserve(void)
{
    if (s.rows==s.row_cap) {
        size_t old=s.row_cap;
        s.row_cap=old ? 2*old : 32;
        SavedRow *p=realloc(s.saved,s.row_cap*sizeof(*p));
        if (!p) abort();
        s.saved=p;
        memory(old*sizeof(*p));
    }
}

static void save(Wide root,unsigned negative,const unsigned *indices,unsigned count,unsigned residual)
{
    reserve();
    if (s.nindices+count>s.index_cap) {
        size_t old=s.index_cap;
        s.index_cap=old ? 2*old : 256;
        while (s.nindices+count>s.index_cap) s.index_cap*=2;
        uint16_t *p=realloc(s.indices,s.index_cap*sizeof(*p));
        if (!p) abort();
        s.indices=p;
        memory(old*sizeof(*p));
    }
    if (s.nindices>UINT32_MAX) abort();
    s.saved[s.rows++]=(SavedRow){root,residual,(uint32_t)s.nindices,(uint16_t)count,
                                   (uint8_t)negative,(uint8_t)mm_rank};
    for (unsigned j=0;j<count;++j) s.indices[s.nindices++]=(uint16_t)indices[j];
    ACCOUNT(++mm_stats.prefix_rows);
}

static int submit(Wide root,unsigned negative,unsigned *indices,unsigned count,unsigned residual)
{
    /* An opaque label that equals any union prime is the very same integer.
       Other residuals keep their integer-valued keys across families. */
    if (residual<MAX_PRIME && s.column[residual]) {
        indices[count++]=s.column[residual]-1;
        residual=1;
        ACCOUNT(++mm_stats.promoted);
    }
    fb_divisor=fused_row(root,negative,indices,count,residual);
    if (fb_divisor) { ACCOUNT(mm_stats.source=1; mm_stats.source_rank=mm_rank); return 1; }
    return 0;
}

static void new_matrix(void)
{
    memory(0);
    fused_begin(s.n,1,s.primes,s.nprimes,0,0);
}

int fb_start(const mpz_t n,unsigned k,const unsigned *primes,unsigned count)
{
    (void)n;
    ACCOUNT(++mm_stats.attempts; mm_stats.choices[mm_rank-1]=k);
    if (s.skip) return 0;
    s.nlocal=count;
    for (unsigned i=0;i<count;++i) {
        unsigned p=primes[i];
        if (p>=MAX_PRIME || count>MAX_COLUMNS) { ACCOUNT(abort()); s.skip=1; return 0; }
        if (!s.column[p]) {
            if (s.nprimes==MAX_COLUMNS) { ACCOUNT(abort()); s.skip=1; return 0; }
            s.primes[s.nprimes]=p;
            s.column[p]=++s.nprimes;
        }
        s.local[i]=s.column[p]-1;
    }
    if (mm_rank>1) return 0;
    new_matrix();
    unsigned previous=s.rows ? s.saved[0].rank : 1;
    for (size_t i=0;i<s.rows;++i) {
        const SavedRow *r=s.saved+i;
        if (!s.shared && r->rank!=previous) new_matrix();
        previous=r->rank;
        unsigned indices[ROW_LIMIT+1];
        for (unsigned j=0;j<r->count;++j) indices[j]=s.indices[r->start+j];
        if (submit(r->root,r->negative,indices,r->count,r->residual)) {
            ACCOUNT(mm_stats.source=2;mm_stats.source_rank=r->rank);
            return 1;
        }
    }
    if (!s.shared && s.rows) new_matrix();
    return 0;
}

#ifdef MM_AUDIT
static void verify(Wide root,unsigned neg,const unsigned *indices,unsigned count,unsigned residual)
{
    mpz_t x,value,n;
    mpz_inits(x,value,n,NULL);
    mpz_import(x,1,1,sizeof(root),0,0,&root);
    mpz_import(n,1,1,sizeof(s.n),0,0,&s.n);
    mpz_mul(x,x,x);
    mpz_submul_ui(x,n,fb_k);
    mpz_set_si(value,neg ? -(long)residual : (long)residual);
    for (unsigned j=0;j<count;++j) mpz_mul_ui(value,value,s.primes[indices[j]]);
    if (mpz_cmp(x,value)) abort();
    mpz_clears(x,value,n,NULL);
}
#endif

int fb_accept(Wide root,const uint16_t *exponents,unsigned residual)
{
    if (s.skip) return 0;
    unsigned indices[ROW_LIMIT+1],n=0,neg=0;
    if (*exponents>ROW_LIMIT) abort();
    for (unsigned j=1;j<=*exponents;++j) {
        unsigned t=exponents[j];
        if (!t) neg^=1;
        else {
            if (t>s.nlocal) abort();
            indices[n++]=s.local[t-1];
        }
    }
    ACCOUNT(verify(root,neg,indices,n,residual);++mm_stats.native_rows);
    if (mm_rank>1) { save(root,neg,indices,n,residual);return 0; }
    return submit(root,neg,indices,n,residual);
}

void mm_select(unsigned top,unsigned prefix,unsigned shared,unsigned enabled)
{
    s.top=top;s.prefix=prefix;s.shared=shared;s.enabled=enabled;
}

typedef int (*Run)(void *,mpz_t,size_t,mpz_t **);
static int split(Run run,void *ctx,mpz_t n,size_t bits,mpz_t **out)
{
    s.n=(Wide)mpz_getlimbn(n,0)|(Wide)mpz_getlimbn(n,1)<<64;
    fb_divisor=0; fb_enabled=s.enabled; s.skip=0; mm_limit=s.prefix;
    int result=0;
    for (mm_rank=2;mm_rank<=s.top;++mm_rank) {
        result=run(ctx,n,bits,out);
        ACCOUNT(if(result==-70) ++mm_stats.missing);
        if(result>0) goto finish;
    }
    mm_rank=1; mm_limit=0;
    result=run(ctx,n,bits,out);
finish:
    if(result>0 && !fb_divisor) { ACCOUNT(mm_stats.source=3;mm_stats.source_rank=mm_rank); }
    if (fb_enabled) {
        memory(0);
        fused_end();
        for(unsigned i=0;i<s.nprimes;++i) s.column[s.primes[i]]=0;
        free(s.saved); free(s.indices);
        s.saved=NULL;s.indices=NULL;s.rows=s.nindices=s.row_cap=s.index_cap=0;
        s.nprimes=0;
    }
    return result;
}

int mm_run1(void *ctx,mpz_t n,size_t bits,mpz_t **out)
{ return split(sr_kmpqs1_run,ctx,n,bits,out); }
int mm_run3(void *ctx,mpz_t n,size_t bits,mpz_t **out)
{ return split(sr_kmpqs3_run,ctx,n,bits,out); }
