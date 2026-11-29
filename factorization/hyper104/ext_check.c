/* Native audit of the third period. Build this file alone: it includes
   crt.c to check all phases of the extension's packed tables. */
#include "crt.c"
#include <assert.h>
#include <inttypes.h>
#include <stdio.h>

enum { WIDTH=256 };
static const unsigned mods[]={64,256,9,5,7,11,13,17,19,23,29};
static unsigned char old_truth[11][WIDTH][WIDTH],new_truth[667][667];
static uint64_t words,cases,legacy_direct,ext_direct,hits,misses,direct_scans,plain_positions;
static uint64_t full_counts,old_roots,new_roots,wraps;

static unsigned euclid(unsigned x,unsigned y)
{
    while (y) { unsigned t=x%y; x=y; y=t; }
    return x;
}

/* Construct the trace set from direct products of unit pairs. This requires
   no inverses, square-class tables, CRT idempotents or quotient coordinates. */
static void traces(unsigned m,size_t pitch,unsigned char *out)
{
    for (unsigned u=1;u<m;++u) if (euclid(u,m)==1)
        for (unsigned v=1;v<m;++v) if (euclid(v,m)==1)
            out[(size_t)(u*v%m)*pitch+(u+v)%m]=1;
}

static void table_checks(void)
{
    for (unsigned i=0;i<11;++i) traces(mods[i],WIDTH,&old_truth[i][0][0]);
    traces(667,667,&new_truth[0][0]);
    for (unsigned n=1;n<667;++n) if (euclid(n,667)==1) {
        for (unsigned a=0;a<667;++a)
            assert(new_truth[n][a]==(old_truth[9][n%23][a%23] && old_truth[10][n%29][a%29]));
        for (unsigned bucket=0;bucket<2;++bucket) {
            unsigned stride=bucket ? 80640 : 2880;
            const Period *period=extra_period+bucket;
            assert(period->m==667);
            const uint64_t *row=period->rows+(size_t)n*period->words;
            uint64_t expected=0;
            for (unsigned bit=0;bit<64;++bit)
                expected|=(uint64_t)new_truth[n][bit*stride%667]<<bit;
            for (unsigned a=0;a<667;++a) {
                assert(slice(row,a)==expected);
                expected=(expected>>1)|((uint64_t)new_truth[n][(a+64)*stride%667]<<63);
                ++words;
            }
        }
    }
}

/* Binary restoring square root runs entirely in integer arithmetic. */
static uint64_t isqrt(CrtWord r)
{
    CrtWord bit=(CrtWord)1<<126,q=0;
    while (bit>r) bit>>=2;
    while (bit) {
        if (r>=q+bit) { r-=q+bit; q=(q>>1)+bit; }
        else q>>=1;
        bit>>=2;
    }
    return (uint64_t)q;
}

static uint64_t start_at(CrtWord n)
{
    uint64_t t=isqrt(4*n);
    return t+((CrtWord)t*t!=4*n);
}

static int isprime(unsigned n)
{
    if (n<2) return 0;
    for (unsigned d=2;d<=n/d;++d) if (n%d==0) return 0;
    return 1;
}

static void raw_counts(CrtWord n,uint64_t start,unsigned terms,uint64_t *old,uint64_t *extra)
{
    /* Walk raw offsets and test every local trace independently. Each
       position here is visited exactly once, including both interval ends. */
    static const unsigned small[]={0,2,3,4,5,6};
    static const unsigned large[]={1,2,3,4,5,6,7,8};
    const unsigned *ids=terms<=65536 ? small : large;
    unsigned nmods=terms<=65536 ? 6 : 8;
    unsigned residue[11];
    for (unsigned i=0;i<11;++i) residue[i]=(unsigned)(n%mods[i]);
    uint64_t old_count=0,extra_count=0;
    for (unsigned i=0;i<terms;++i) {
        uint64_t a=start+i;
        unsigned j=0;
        while (j<nmods) {
            unsigned id=ids[j];
            if (!old_truth[id][residue[id]][a%mods[id]]) break;
            ++j;
        }
        if (j!=nmods) continue;
        ++old_count;
        if (old_truth[9][residue[9]][a%23] && old_truth[10][residue[10]][a%29]) ++extra_count;
    }
    *old=old_count; *extra=extra_count;
}

static uint64_t plain_split(CrtWord n,uint64_t start,unsigned terms)
{
    ++direct_scans;
    for (unsigned i=0;i<terms;++i) {
        uint64_t a=start+i;
        CrtWord delta=(CrtWord)a*a-4*n;
        uint64_t y=isqrt(delta);
        ++plain_positions;
        if ((CrtWord)y*y!=delta || ((a-y)&1)) continue;
        uint64_t p=(a-y)/2;
        if (p>1 && (CrtWord)p*((a+y)/2)==n) return p;
    }
    return 0;
}

static void check(CrtWord n,uint64_t p,uint64_t q,unsigned terms,int enumerate,int count)
{
    assert((!q && n==p) || (p<q && n==(CrtWord)p*q));
    uint64_t start=start_at(n);
    uint64_t target=q ? p+q-start : UINT64_MAX;
    uint64_t factor=(q && target<terms) ? p : 0;
    if (enumerate) assert(plain_split(n,start,terms)==factor);

    unsigned primes[]={3,5,7,11,13,17,19};
    unsigned length=terms<=65536 ? 5 : 7;
    unsigned common=0;
    for (unsigned i=0;i<length;++i) if (n%primes[i]==0) { common=primes[i]; break; }
    unsigned new_common=common;
    if (!new_common && n%23==0) new_common=23;
    if (!new_common && n%29==0) new_common=29;
    CrtStats s4,s5;
    CrtWord d4=crt_split(n,terms,4,&s4),d5=crt_split(n,terms,5,&s5);
    if (common) {
        assert((!!d4)==(q!=0) && d4==d5);
        assert(!s4.roots && !s5.roots && s4.offset==UINT32_MAX && s5.offset==UINT32_MAX);
        ++legacy_direct;
    } else {
        assert(d4==factor);
        assert(s4.offset==(factor ? target : UINT32_MAX));
        if (new_common) {
            assert(d5==(q ? new_common : 0));
            assert(!s5.roots && s5.offset==UINT32_MAX);
            ++ext_direct;
        } else {
            assert(d5==factor && s5.offset==s4.offset && s5.roots<=s4.roots);
            if (factor) ++hits; else ++misses;
            if (!factor && count) {
                uint64_t old,extra;
                raw_counts(n,start,terms,&old,&extra);
                assert(s4.roots==old && s5.roots==extra);
                assert(s4.candidates==old && s5.candidates==extra);
                old_roots+=old; new_roots+=extra; ++full_counts;
            }
        }
    }
    assert(!d5 || (d5>1 && d5<n && n%d5==0));
    ++cases;
}

static void wrap_cases(void)
{
    /* p+q=0 mod 667. In the large setting, the containing progression
       runs beyond its first 64-position block before the split. */
    for (unsigned bucket=0;bucket<2;++bucket) {
        unsigned p=101,low=bucket ? 5500000 : 5500;
        unsigned q=(low/1334+1)*1334-p;
        while (!isprime(q)) q+=1334;
        CrtWord n=(CrtWord)p*q;
        unsigned off=(unsigned)(p+q-start_at(n));
        assert((p+q)%667==0 && (off+1<=65536)==(bucket==0));
        assert(off>(bucket ? 64*80640u : 2880u));
        check(n,p,q,off,0,1);
        check(n,p,q,off+1,0,0);
        ++wraps;
    }
}

static void manifest(const char *path)
{
    FILE *f=fopen(path,"r"); assert(f);
    char line[512]; assert(fgets(line,sizeof(line),f));
    unsigned rows=0;
    while (fgets(line,sizeof(line),f)) {
        unsigned seed,id,bits; uint64_t p,q; char hex[40];
        assert(sscanf(line,"%u %u %u %39s %" SCNx64 " %" SCNx64,&seed,&id,&bits,hex,&p,&q)==6);
        CrtWord n=0;
        for (const char *s=hex;*s;++s) {
            unsigned d=(unsigned)(*s>='a' ? *s-'a'+10 : *s-'0'); assert(d<16);
            n=16*n+d;
        }
        assert(bits>=72 && bits<=104 && n>>(bits-1)==1 && n==(CrtWord)p*q);
        unsigned bounds[]={1,64,65,65536,65537,1u<<20};
        for (unsigned i=0;i<sizeof(bounds)/sizeof(*bounds);++i)
            check(n,p,q,bounds[i],i<=2 && rows%9==0,i<3 || rows%29==0);
        if (rows%43==0) check(n,p,q,1u<<27,0,0);
        uint64_t off=p+q-start_at(n);
        if (off && off<(1u<<27)) {
            check(n,p,q,(unsigned)off,0,0);
            check(n,p,q,(unsigned)off+1,0,0);
        }
        ++rows;
    }
    assert(!ferror(f) && rows==396);
    fclose(f);
}

int main(int argc,char **argv)
{
    if (argc!=2) return 2;
    size_t base=crt_init(),extra=crt_extended_init();
    assert(base==346036 && crt_init()==base && crt_extended_init()==extra);
    table_checks();
    for (unsigned p=3;p<256;p+=2) if (isprime(p)) {
        check(p,p,0,1025,1,1);
        for (unsigned q=p+2;q<256;q+=2) if (isprime(q)) {
            CrtWord n=(CrtWord)p*q;
            unsigned off=(unsigned)(p+q-start_at(n));
            if (off) check(n,p,q,off,1,1);
            check(n,p,q,off+1,1,0);
        }
    }
    wrap_cases();
    manifest(argv[1]);
    crt_clear(); crt_clear();
    assert(crt_init()==base && crt_extended_init()==extra);
    check((CrtWord)101*103,101,103,1,1,1);
    crt_clear();
    printf("base_bytes\t%zu\nextension_bytes\t%zu\nperiod_words\t%" PRIu64
           "\nsearch_cases\t%" PRIu64 "\nlegacy_gcd_cases\t%" PRIu64 "\nextra_gcd_cases\t%" PRIu64
           "\nunit_splits\t%" PRIu64 "\nunit_exhaustions\t%" PRIu64
           "\nnaive_square_scans\t%" PRIu64 "\nnaive_square_positions\t%" PRIu64
           "\nfull_candidate_counts\t%" PRIu64 "\nmode4_counted_roots\t%" PRIu64
           "\nmode5_counted_roots\t%" PRIu64 "\nexplicit_wrap_witnesses\t%" PRIu64 "\n",
           base,extra,words,cases,legacy_direct,ext_direct,hits,misses,
           direct_scans,plain_positions,full_counts,old_roots,new_roots,wraps);
}
