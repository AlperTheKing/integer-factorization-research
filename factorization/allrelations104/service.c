#include "service.h"
#include <flint/ulong_extras.h>
#include <inttypes.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>

enum { MAX_BASE = 1088, MAX_EXTRA = 16, LP_LIMIT = 1u << 20 };
typedef __int128 Signed;
typedef FusedWord Wide;
typedef struct { unsigned p, root, cut, inverse_a; } Anchor;

unsigned fb_enabled, fb_attempts, fb_polys, fb_k;
unsigned service_cap, service_degree;
FusedWord fb_divisor;
ServiceStats service_stats;
#ifdef SERVICE_AUDIT
#define COUNT(field) (++service_stats.field)
#else
#define COUNT(field) ((void)0)
#endif
static struct {
    Wide kn;
    unsigned primes[MAX_BASE], count, two;
    uint64_t inverse[MAX_BASE], limit[MAX_BASE], previous_a;
    Anchor anchor[MAX_EXTRA];
} plan;

static uint64_t inv_odd(uint64_t p)
{
    uint64_t inverse=1;
    for (unsigned j=0;j<6;++j) inverse*=2-p*inverse;
    return inverse;
}

void service_end(void)
{
    fused_end();
}

int service_begin(const mpz_t n,unsigned k,const unsigned *base,unsigned count,double scale)
{
    COUNT(attempts);
    Wide input=(Wide)mpz_getlimbn(n,0) | (Wide)mpz_getlimbn(n,1)<<64;
    if (count+service_cap>MAX_BASE || service_cap>MAX_EXTRA) abort();
    plan.kn=input*k;
    plan.count=count;
    plan.previous_a=0;
    plan.two=count;
    unsigned largest=0;
    for (unsigned i=0;i<count;++i) {
        unsigned p=base[i];
        plan.primes[i]=p;
        if (p>largest) largest=p;
        if (p==2) plan.two=i;
        else if (service_cap) {
            plan.inverse[i]=inv_odd(p);
            plan.limit[i]=UINT64_MAX/p;
        }
    }
    if (plan.two==count) abort();
    for (unsigned j=0, p=largest;j<service_cap;) {
        p=n_nextprime(p,1);
        if (p>=LP_LIMIT || p>=65536) abort();
        unsigned res=(unsigned)(plan.kn%p);
        if (!res) {
            if (input%p==0 && input>p) { fb_divisor=p; return 1; }
            continue;
        }
        unsigned root=n_sqrtmod(res,p);
        if (!root) continue;
        int cut=128-(int)floor(0.5+scale*log((double)p));
        if (cut<0) cut=0;
        plan.anchor[j]=(Anchor){p,root,(unsigned)cut,0};
        plan.primes[count+j]=p;
        ++j;
    }
#ifdef SERVICE_VERIFY
    gmp_fprintf(stderr,"B %Zx %u %u",n,k,count);
    for (unsigned j=0;j<count+service_cap;++j) fprintf(stderr," %u",plan.primes[j]);
    fputc('\n',stderr);
#endif
    fb_divisor=fused_begin(input,k,plan.primes,count+service_cap,0,0);
    return fb_divisor!=0;
}

/* All native rows still have their original valid integer cofactor. A cofactor
   equal to a promoted prime is instead represented by its shared base column. */
static unsigned anchor_index(unsigned q)
{
    for (unsigned j=0;j<service_cap;++j)
        if (plan.anchor[j].p==q) return j;
    return service_cap;
}

static int submit(Wide x,unsigned neg,unsigned *indices,unsigned count,unsigned residual)
{
    unsigned slot=anchor_index(residual);
    if (slot<service_cap) {
        indices[count++]=plan.count+slot;
        residual=1;
    }
    fb_divisor=fused_row(x,neg,indices,count,residual);
    if (fb_divisor) COUNT(online);
    return fb_divisor!=0;
}

int fb_accept(Wide x,const uint16_t *exps,unsigned residual)
{
    unsigned indices[258],used=0,neg=0;
    if (*exps>256) abort();
    for (unsigned j=1;j<=*exps;++j) {
        if (exps[j]) indices[used++]=exps[j]-1;
        else neg^=1;
    }
    COUNT(native);
    return submit(x,neg,indices,used,residual);
}

static int position(uint64_t a,int64_t b,Signed c,int x,unsigned slot,
                    const unsigned *ap,unsigned na)
{
    Anchor *anchor=plan.anchor+slot;
    Signed linear=(Signed)a*x+b;
    Signed signed_value=(linear+b)*x+c;
    Wide value=(Wide)(signed_value<0 ? -signed_value : signed_value);
    if (!value) return 0;
    uint64_t z;
    if (value<=UINT64_MAX) {
        uint64_t word=(uint64_t)value;
        if (word%anchor->p) abort();
        z=word/anchor->p;
    } else {
        if (value%anchor->p) abort();
        value/=anchor->p;
        if (value>UINT64_MAX) { COUNT(wide); return 0; }
        z=(uint64_t)value;
    }
    unsigned row[130], used=0;
    unsigned two=__builtin_ctzll(z);
    z>>=two;
    for (unsigned j=0;j<two;++j) row[used++]=plan.two;
    for (unsigned i=0;i<plan.count && z>1;++i) {
        if (i==plan.two) continue;
        uint64_t quotient=z*plan.inverse[i];
        while (quotient<=plan.limit[i]) {
            row[used++]=i;
            z=quotient;
            quotient=z*plan.inverse[i];
        }
    }
    if (z!=1) {
        if (service_degree==1 || z>=LP_LIMIT || !n_is_prime(z)) return 0;
        /* For two promoted factors only the smaller anchor emits the edge. */
        unsigned other=anchor_index((unsigned)z);
        if (other<slot) return 0;
        COUNT(two);
        if (z==anchor->p) COUNT(square);
    } else {
        COUNT(one);
    }
    row[used++]=plan.count+slot;
    for (unsigned j=0;j<na;++j) row[used++]=ap[j];
#ifdef SERVICE_VERIFY
    fprintf(stderr,"E %" PRIu64 " %" PRId64 " %d %u %" PRIu64 " %u",a,b,x,anchor->p,z,used);
    for (unsigned j=0;j<used;++j) fprintf(stderr," %u",plan.primes[row[j]]);
    fputc('\n',stderr);
#endif
    return submit((Wide)(linear<0 ? -linear : linear),signed_value<0,row,used,(unsigned)z);
}

int service_scan(uint64_t a,int64_t b,const uint8_t *score,unsigned size,unsigned disp,
                 const uint8_t *active,unsigned pool)
{
    if (!a || a>=(UINT64_C(1)<<62) || b<=-(INT64_C(1)<<62) || b>=(INT64_C(1)<<62)) return 0;
    Signed c=((Signed)b*b-(Signed)plan.kn)/(Signed)a;
    unsigned ap[32],na=0;
    if (pool>32 || pool>plan.count) abort();
    for (unsigned j=0;j<pool;++j) if (active[j]) ap[na++]=plan.count-pool+j;
    for (unsigned j=0;j<service_cap;++j) {
        Anchor *h=plan.anchor+j;
        unsigned p=h->p;
        if (plan.previous_a!=a) h->inverse_a=n_invmod(a%p,p);
        int bmod=(int)(b%(int64_t)p);
        if (bmod<0) bmod+=p;
        for (unsigned side=0;side<2;++side) {
            unsigned r=side ? p-h->root : h->root;
            unsigned at=((uint64_t)(r+p-(unsigned)bmod)*h->inverse_a+disp)%p;
            for (;at<size;at+=p) {
                COUNT(visits);
                if (score[at]<h->cut || score[at]>=128) continue;
                COUNT(inspected);
                if (position(a,b,c,(int)at-(int)disp,j,ap,na)) return 1;
            }
        }
    }
    plan.previous_a=a;
    return 0;
}
