#include "service.h"
#include "geometry.h"
#include <inttypes.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>
typedef FusedWord Wide;
typedef __int128 Signed;
enum { MAXBASE=1088, MAXEXP=256, LPBOUND=1u<<20 };
typedef struct { unsigned p,log,r1,r2; uint64_t inv,limit; } Prime;
static struct {
    Prime p[MAXBASE];
    Wide n,kn;
    uint64_t h;
    unsigned count,two,accept,poly;
    double units;
    uint16_t *score;
    unsigned capacity;
} plan;
unsigned fb_enabled,fb_attempts,fb_polys,fb_k;
unsigned hm_last,hm_den,hm_integer;
Wide fb_divisor;
HMStats hm_stats;
#ifdef HM_AUDIT
static int emit_rows;
#define AUDIT(x) do{x;}while(0)
#else
#define AUDIT(x) ((void)0)
#endif
size_t hm_plan_bytes(void) {return sizeof(plan);}
int hm_pending(void) {return plan.poly<hm_last;}

static void memory(void) {
    AUDIT(size_t bytes=fused_workspace_bytes()+plan.capacity*sizeof(uint16_t);
          if(bytes>hm_stats.workspace)hm_stats.workspace=bytes);
}

void hm_end(void) {
    memory(); fused_end(); free(plan.score);plan.score=NULL;plan.capacity=0;
}

int hm_begin(const mpz_t n,unsigned k,const unsigned *base,unsigned count,double scale,unsigned accept) {
    memory();plan.n=(Wide)mpz_getlimbn(n,0)|(Wide)mpz_getlimbn(n,1)<<64;
    plan.kn=plan.n*k;plan.poly=0;plan.count=count;plan.units=scale*log(2.0);plan.accept=accept;
    if(count>MAXBASE)abort();
    if(hm_den>1) {
        plan.h=hm_isqrt128(plan.kn);
        for(unsigned i=0;i<count;++i) {
            unsigned p=base[i];plan.p[i].p=p;plan.p[i].log=(unsigned)(0.5+scale*log((double)p));
            if(p==2)plan.two=i;
            else {
                uint64_t inv=1;for(unsigned j=0;j<6;++j)inv*=2-p*inv;
                plan.p[i].inv=inv;plan.p[i].limit=UINT64_MAX/p;
            }
        }
    } else {
        /* Needed solely by the untimed native-row reconstructor. */
        AUDIT(for(unsigned i=0;i<count;++i)plan.p[i].p=base[i]);
    }
#ifdef HM_AUDIT
    emit_rows=getenv("ASAL_HM_AUDIT_STREAM")!=NULL;
    if(emit_rows)gmp_fprintf(stderr,"B %Zx %u %u %u %u\n",n,k,hm_last,hm_den,hm_integer);
#endif
    AUDIT(++hm_stats.attempts);
    fb_divisor=fused_begin(plan.n,k,base,count,0,0);
    return fb_divisor!=0;
}

static int submit(Wide y,unsigned neg,unsigned *idx,unsigned n,unsigned residual,unsigned v) {
#ifdef HM_AUDIT
    mpz_t t,kn,r;mpz_inits(t,kn,r,NULL);
    mpz_import(t,1,1,sizeof(y),0,0,&y);mpz_mul(t,t,t);
    mpz_import(kn,1,1,sizeof(plan.kn),0,0,&plan.kn);
    mpz_submul_ui(t,kn,v*v);
    mpz_set_si(r,neg?-(long)residual:(long)residual);
    for(unsigned j=0;j<n;++j)mpz_mul_ui(r,r,plan.p[idx[j]].p);
    if(mpz_cmp(r,t))abort();
    if(emit_rows) {
        fprintf(stderr,"R %u %016" PRIx64 "%016" PRIx64 " %u %u",v,(uint64_t)(y>>64),(uint64_t)y,neg,residual);
        for(unsigned j=0;j<n;++j)fprintf(stderr," %u",plan.p[idx[j]].p);
        fputc('\n',stderr);
    }
    mpz_clears(t,r,kn,NULL);
#endif
    fb_divisor=fused_row(y,neg,idx,n,residual);
    return fb_divisor!=0;
}

int fb_accept(Wide y,const uint16_t *exp,unsigned residual) {
    unsigned idx[MAXEXP],n=0,neg=0;
    if(*exp>MAXEXP)abort();
    for(unsigned j=1;j<=*exp;++j) {
        if(exp[j])idx[n++]=exp[j]-1;else neg^=1;
    }
    AUDIT(++hm_stats.native_rows);
    if(!submit(y,neg,idx,n,residual,1))return 0;
    AUDIT(hm_stats.source=1);return 1;
}

static unsigned residue(int64_t a,unsigned p) {
    int64_t r=a%(int64_t)p;return (unsigned)(r<0 ? r+p : r);
}

static Signed norm(uint64_t a,int64_t b,Signed c,int64_t u,unsigned v) {
    return ((Signed)a*u+2*(Signed)b*v)*u+c*v*v;
}

static Wide magnitude(Signed x) {return (Wide)(x<0?-x:x);}

static unsigned bits(Wide z) {
    if(z>>64)return 128u-__builtin_clzll((uint64_t)(z>>64));
    return z?64u-__builtin_clzll((uint64_t)z):0;
}

static int verify_position(uint64_t a,int64_t b,Signed c,int64_t u,unsigned v,
                           const unsigned *ap,unsigned na) {
    Signed raw=norm(a,b,c,u,v);Wide z=magnitude(raw);
    if(!z)return 0;
    unsigned idx[MAXEXP],n=0;
    unsigned e=(uint64_t)z ? __builtin_ctzll((uint64_t)z) : 64u+__builtin_ctzll((uint64_t)(z>>64));
    for(unsigned j=0;j<e;++j)idx[n++]=plan.two;
    z>>=e;
    for(unsigned i=0;i<plan.count && z>1;++i) {
        if(i==plan.two)continue;
        const Prime *p=plan.p+i;
        if(z>UINT64_MAX) {
            while(z>UINT64_MAX && z%p->p==0) {z/=p->p;idx[n++]=i;}
            if(z>UINT64_MAX)continue;
        }
        uint64_t word=(uint64_t)z, q=word*p->inv;
        while(q<=p->limit) {idx[n++]=i;word=q;q=word*p->inv;}
        z=word;
    }
    if(z>=LPBOUND)return 0;
    for(unsigned j=0;j<na;++j)idx[n++]=ap[j];
    if(n>MAXEXP)abort();
    AUDIT(++hm_stats.side_rows);
    Wide y=magnitude((Signed)a*u+(Signed)b*v);
    if(!submit(y,raw<0,idx,n,(unsigned)z,v))return 0;
    AUDIT(hm_stats.source=2);return 1;
}

static void mark(hm_band band,unsigned step,unsigned v,unsigned p,unsigned weight,unsigned root,
                 uint64_t a,int64_t b,Signed c) {
    unsigned shifted=(root*v+p-residue(band.lo,p))%p;
    if(step==2)shifted=(shifted+(shifted&1u ? p : 0))>>1;
#ifdef HM_AUDIT
    if(shifted<band.len && norm(a,b,c,band.lo+(int64_t)step*shifted,v)%p)abort();
#endif
    for(unsigned j=shifted;j<band.len;j+=p)plan.score[j]+=weight;
}

static int sieve(hm_band band,unsigned v,uint64_t a,int64_t b,Signed c,
                 const unsigned *ap,unsigned na) {
#ifdef HM_DENSE
    unsigned step=1;
#else
    unsigned step=(v&1u)?1:2;
#endif
    unsigned offset=step==2 && !(band.lo&1);
    hm_band samples={band.lo+offset,(band.len+step-1-offset)/step};
    if(!samples.len)return 0;
    if(samples.len>plan.capacity) {
        plan.capacity=samples.len;
        uint16_t *score=realloc(plan.score,samples.len*sizeof(*score));
        if(!score)abort();plan.score=score;
    }
    unsigned table[32];unsigned log2=plan.p[plan.two].log;
    for(unsigned j=0;j<32;++j) {
        unsigned x=(unsigned)norm(a,b,c,(samples.lo+j*step)%32,v)&31;
        table[j]=log2*(x?__builtin_ctz(x):5u);
    }
    for(unsigned j=0;j<samples.len;++j)plan.score[j]=table[j%32];
    AUDIT(++hm_stats.bands;hm_stats.slots+=band.len;hm_stats.painted+=samples.len;
          for(unsigned j=0;j<band.len;++j)hm_stats.primitive+=hm_primitive(band.lo+j,v));
    for(unsigned i=0;i<plan.count;++i) {
        if(i==plan.two)continue;
        Prime *p=plan.p+i;
        if(v%p->p==0) {
            if(a%p->p==0)for(unsigned j=0;j<samples.len;++j)plan.score[j]+=p->log;
            continue;
        }
        mark(samples,step,v,p->p,p->log,p->r1,a,b,c);
        if(p->r1!=p->r2)mark(samples,step,v,p->p,p->log,p->r2,a,b,c);
    }
    for(unsigned lo=0;lo<band.len;lo+=32) {
        unsigned hi=lo+32<band.len ? lo+32 : band.len;
        unsigned nbits=bits(magnitude(norm(a,b,c,band.lo+(lo+hi-1)/2,v)));
        int remaining=(int)nbits-1-(int)plan.accept-2;
        unsigned cut=remaining>0?(unsigned)(remaining*plan.units):0;
        unsigned first=(lo+step-1-offset)/step, last=(hi+step-1-offset)/step;
        for(unsigned j=first;j<last;++j) {
            int64_t u=samples.lo+(int64_t)j*step;
            if(plan.score[j]<cut || !hm_primitive(u,v))continue;
            AUDIT(++hm_stats.qualified);
            if(verify_position(a,b,c,u,v,ap,na))return 1;
        }
    }
    return 0;
}

int hm_side(uint64_t a,int64_t b,unsigned length,unsigned disp,const uint16_t *fb,
            const uint16_t *kroots,const uint16_t *a_roots,const uint8_t *active,
            unsigned nk,unsigned ordinary,unsigned pool) {
    if(++plan.poly>hm_last)return 0;
    if(!a || a>=(UINT64_C(1)<<62) || b<=-(INT64_C(1)<<62) || b>=(INT64_C(1)<<62))return 0;
    Signed c=((Signed)b*b-(Signed)plan.kn)/(Signed)a;
    unsigned ap[32],na=0;if(pool>32 || nk+ordinary+pool!=plan.count)abort();
    for(unsigned i=0;i<plan.count;++i) {
        Prime *p=plan.p+i;int r1,r2;
        if(i<nk)r1=r2=kroots[i];
        else if(i<nk+ordinary) {
            unsigned j=i-nk;r1=fb[2*j];r2=fb[2*j+1];
        } else {
            unsigned j=i-nk-ordinary;r1=a_roots[2*j];r2=a_roots[2*j+1];
            if(active[j]) {ap[na++]=i;r2=r1;}
        }
        p->r1=residue((int64_t)r1-disp,p->p);p->r2=residue((int64_t)r2-disp,p->p);
    }
    AUDIT(++hm_stats.side_polys);
    unsigned extended_left=0,extended_right=0;
    for(unsigned v=2;v<=hm_den;++v) {
        hm_band bands[2];unsigned count=hm_bands(a,b,plan.h,length,disp,v,bands);
        if(hm_integer) {
            unsigned total=bands[0].len+(count==2 ? bands[1].len : 0);
            unsigned left=total/2,right=total-left;
            extended_left+=left;
            bands[0]=(hm_band){-(int64_t)disp-extended_left,left};
            bands[1]=(hm_band){(int64_t)length-disp+extended_right,right};
            extended_right+=right;count=2;
        }
        for(unsigned j=0;j<count;++j)
            if(sieve(bands[j],hm_integer?1:v,a,b,c,ap,na))return 1;
    }
    return 0;
}
