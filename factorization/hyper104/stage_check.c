/* Also inspect every generated local table. The split oracle below uses
   integer square roots and an unfiltered integer-by-integer search. */
#include "stage.c"
#include <inttypes.h>
#include <stdio.h>

static uint64_t isqrt_exact(HyperWord x)
{
    HyperWord result=0,bit=(HyperWord)1<<126;
    while (bit>x) bit>>=2;
    while (bit) {
        if (x>=result+bit) { x-=result+bit; result=(result>>1)+bit; }
        else result>>=1;
        bit>>=2;
    }
    return (uint64_t)result;
}

static uint64_t divisor(HyperWord n,HyperWord x)
{
    HyperWord a=n;
    while (x) { HyperWord next=a%x; a=x; x=next; }
    return a>1 && a<n ? (uint64_t)a : 0;
}

static uint64_t oracle(HyperWord n,unsigned k,uint32_t terms,uint32_t *offset)
{
    *offset=UINT32_MAX;
    if (!terms) return 0;
    uint64_t d=divisor(n,k);
    if (d) return d;
    HyperWord discr=(HyperWord)4*k*n;
    uint64_t start=isqrt_exact(discr);
    if ((HyperWord)start*start!=discr) ++start;
    for (uint64_t i=0;i<terms;++i) {
        uint64_t a=start+i;
        HyperWord diff=(HyperWord)a*a-discr;
        uint64_t b=isqrt_exact(diff);
        if ((HyperWord)b*b!=diff) continue;
        d=divisor(n,a-b);
        if (!d) d=divisor(n,a+b);
        if (d) { *offset=(uint32_t)i; return d; }
    }
    return 0;
}

static uint64_t cases,positive,direct,negative,boundaries,local;

static void all_methods(HyperWord n,unsigned k,uint32_t terms,uint64_t ref,uint32_t pos)
{
    for (unsigned m=0;m<=HYPER_STRIDE_MASK;++m) {
        HyperStats s;
        HyperWord d=hyper_split(n,k,terms,m,&s);
        uint64_t span=pos!=UINT32_MAX ? (uint64_t)pos+1 : ref ? 0 : terms;
        if (d!=ref || s.split_offset!=pos || s.span!=span || s.roots>s.survivors ||
            s.survivors>span || (d && (n%d || d<=1 || d>=n))) {
            fprintf(stderr,"mismatch n=%" PRIx64 ":%016" PRIx64 " k=%u terms=%" PRIu32
                    " m=%u factor=%" PRIu64 "/%" PRIu64 " pos=%" PRIu32 "/%" PRIu32 "\n",
                    (uint64_t)(n>>64),(uint64_t)n,k,terms,m,(uint64_t)d,ref,s.split_offset,pos);
            abort();
        }
    }
    ++cases;
    if (!ref) ++negative; else if (pos==UINT32_MAX) ++direct; else ++positive;
}

static void check(HyperWord n,unsigned k,uint32_t terms,int boundary)
{
    uint32_t pos;
    uint64_t f=oracle(n,k,terms,&pos);
    all_methods(n,k,terms,f,pos);
    if (boundary && pos!=UINT32_MAX) {
        all_methods(n,k,pos,0,UINT32_MAX);
        all_methods(n,k,pos+1,f,pos);
        ++boundaries;
    }
}

static int residue(unsigned v,unsigned m)
{
    for (unsigned b=0;b<=m/2;++b) if (b*b%m==v) return 1;
    return 0;
}

static void check_tables(void)
{
    uint8_t criterion[WHEEL];
    for (unsigned x=0;x<WHEEL;++x) criterion[x]=(uint8_t)residue(x,WHEEL);
    for (unsigned q=0;q<WHEEL/4;++q) {
        for (unsigned a=0;a<WHEEL;++a) {
            unsigned delta=0;
            while (!criterion[((a+delta)*(a+delta)+WHEEL-4*q)%WHEEL]) ++delta;
            if (delta!=tables.wheel[q][a]) abort();
            ++local;
        }
    }
    for (unsigned x=0;x<256;++x) criterion[x]=(uint8_t)residue(x,256);
    for (unsigned q=0;q<PLAN_COUNT;++q) {
        const Plan *plan=&tables.plans[q],*raw=&tables.raw[q%64];
        for (unsigned a=0;a<768;++a) {
            unsigned target=criterion[(a*a+768-4*q)%256];
            if (((raw->bits[(a%256)/64]>>(a%64))&1)!=target) abort();
            if (q%3==2) target &= a%3==0;
            unsigned member=0;
            if (a%plan->stride==plan->origin) {
                unsigned j=((a-plan->origin)/plan->stride)%256;
                member=(unsigned)(plan->bits[j/64]>>(j%64))&1;
            }
            if (target!=member) abort();
            ++local;
        }
    }
    for (unsigned j=0;j<PRIME_COUNT;++j) {
        unsigned p=primes[j];
        for (unsigned x=0;x<p;++x) criterion[x]=(uint8_t)residue(x,p);
        for (unsigned d=0;d<p;++d) for (unsigned h=0;h<p;++h) {
            uint64_t word=tables.phase[tables.bases[j]+d*p+h];
            for (unsigned u=0;u<64;++u) {
                unsigned a=h+u;
                unsigned target=criterion[(a*a+p-d)%p];
                if (target!=((word>>u)&1)) abort();
                ++local;
            }
        }
    }
}

int main(void)
{
    size_t bytes=hyper_init();
    if (hyper_init()!=bytes) abort();
    check_tables();
    for (unsigned n=3;n<=2047;n+=2)
        for (unsigned k=1;k<=48;++k) check(n,k,(n*13u+k*31u)%197,(n+k)%13==0);
    /* Complete small periodic slices, endpoints straddling 64-position blocks. */
    const uint32_t windows[]={0,1,2,7,63,64,65,127,128,129,959,960,961,4096};
    const unsigned ks[]={1,2,3,5,8,15,24,35,63,64,255,4095,65521,65535};
    for (unsigned b=36;b<=52;b+=2) {
        uint64_t p=(UINT64_C(1)<<(b-1))+2351;
        for (unsigned j=0;j<sizeof(windows)/sizeof(*windows);++j) {
            uint64_t off=isqrt_exact((HyperWord)2*p*(2*windows[j]+1));
            uint64_t q=p+(off|1)+1;
            HyperWord n=(HyperWord)p*q;
            check(n,1,windows[j]+3,1);
            check(n,ks[j],windows[(j+4)%14],0);
        }
    }
    for (unsigned j=0;j<sizeof(ks)/sizeof(*ks);++j)
        check(((HyperWord)1<<104)-17,ks[j],2048,1);
    /* Square and nonsquare horizons near 2^104; no huge miss scans. */
    uint64_t p=(UINT64_C(1)<<52)-1;
    check((HyperWord)p*p,1,UINT32_MAX,1);
    check((HyperWord)p*(p-2),1,UINT32_MAX,1);
    printf("shared_table_bytes\t%zu\nlocal_mask_and_jump_checks\t%" PRIu64
           "\noracle_cases\t%" PRIu64 "\nmethod_comparisons\t%" PRIu64
           "\nsearch_splits\t%" PRIu64 "\ndirect_gcd_splits\t%" PRIu64
           "\nexhaustions\t%" PRIu64 "\nfirst_hit_boundaries\t%" PRIu64 "\n",
           bytes,local,cases,4*cases,positive,direct,negative,boundaries);
}
