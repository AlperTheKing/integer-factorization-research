/* Includes private tables to check every local orbit and the normalized group lists.
   The independent membership construction enumerates unit products (u,v). */
#include "crt.c"
#include <assert.h>
#include <inttypes.h>
#include <stdio.h>

#ifndef CRT_CHECK_METHODS
#define CRT_CHECK_METHODS 5
#endif

static uint8_t truth[9][MAX_RES][MAX_RES];
static uint64_t state=UINT64_C(104973);
static uint64_t local_n,local_cells,scale_cells,group_n,group_cells,reductions,intervals,period_words;
static uint64_t inputs,hits,misses,direct_hits,counted,actual_candidates,wrap_hits;

static uint64_t nextword(void)
{
    state^=state<<13; state^=state>>7; state^=state<<17;
    return state;
}

static unsigned euclid(unsigned a,unsigned b)
{
    while (b) { unsigned next=a%b; a=b; b=next; }
    return a;
}

static uint64_t integer_root(CrtWord x)
{
    CrtWord bit=(CrtWord)1<<126,res=0;
    while (bit>x) bit>>=2;
    while (bit) {
        if (x>=res+bit) { x-=res+bit; res=(res>>1)+bit; }
        else res>>=1;
        bit>>=2;
    }
    return (uint64_t)res;
}

static void local_tables(void)
{
    for (unsigned id=0;id<9;++id) {
        const Local *l=&locals[id];
        unsigned m=l->m;
        for (unsigned u=0;u<m;++u) for (unsigned v=0;v<m;++v)
            if (euclid(u,m)==1 && euclid(v,m)==1) truth[id][(u*v)%m][(u+v)%m]=1;
        for (unsigned n=0;n<m;++n) {
            if (euclid(n,m)!=1) {
                assert(!l->rows[n].count && !l->scale[n]);
                continue;
            }
            uint8_t seen[MAX_RES]={0},scaled[MAX_RES]={0};
            assert(l->class_id[n]<l->classes);
            unsigned rep=l->rep[l->class_id[n]],scale=l->scale[n];
            assert(euclid(scale,m)==1 && rep*scale*scale%m==n);
            for (unsigned j=0;j<l->rows[n].count;++j) {
                unsigned a=l->rows[n].value[j];
                assert(a<m && !seen[a]); seen[a]=1;
            }
            for (unsigned a=0;a<m;++a) if (truth[id][rep][a]) scaled[a*scale%m]=1;
            assert(!memcmp(seen,truth[id][n],m) && !memcmp(seen,scaled,m));
            for (unsigned c=1;c<m;++c) if (euclid(c,m)==1) {
                unsigned target=(n*c*c)%m;
                for (unsigned a=0;a<m;++a)
                    assert(truth[id][n][a]==truth[id][target][a*c%m]);
                scale_cells+=m;
            }
            ++local_n;
            local_cells+=m;
        }
    }
}

static int admissible(const Group *g,unsigned n,unsigned a)
{
    for (unsigned j=0;j<g->parts;++j) {
        const Local *l=g->part[j];
        size_t id=(size_t)(l-locals);
        if (!truth[id][n%l->m][a%l->m]) return 0;
    }
    return 1;
}

static void compare_group(const Group *g,unsigned n,unsigned normalize)
{
    uint8_t *want=calloc(g->m,1),*seen=calloc(g->m,1);
    assert(want && seen && euclid(normalize,g->m)==1);
    unsigned total=0;
    for (unsigned a=0;a<g->m;++a) if (admissible(g,n,a)) {
        want[(uint64_t)a*normalize%g->m]=1; ++total;
    }
    for (int orbit=0;orbit<2;++orbit) {
        uint32_t list[LIST];
        unsigned count=materialize(g,n,normalize,orbit,list);
        assert(count==total);
        memset(seen,0,g->m);
        for (unsigned j=0;j<count;++j) {
            unsigned a=list[j]; assert(a<g->m && !seen[a]); seen[a]=1;
        }
        assert(!memcmp(seen,want,g->m));
    }
    free(want); free(seen);
    ++group_n; group_cells+=g->m;
}

static void group_tables(void)
{
    for (unsigned j=0;j<GROUPS;++j) {
        Group *g=&groups[j];
        for (unsigned t=0;t<g->templates;++t) {
            uint64_t n=0;
            unsigned code=t;
            for (unsigned z=0;z<g->parts;++z) {
                Local *l=g->part[z];
                n+=(uint64_t)l->rep[code%l->classes]*g->weight[z];
                code/=l->classes;
            }
            compare_group(g,(unsigned)(n%g->m),1);
        }
        for (unsigned k=0;k<64;++k) {
            unsigned n,scale;
            do {n=(unsigned)(nextword()%g->m);} while (euclid(n,g->m)!=1);
            do {scale=(unsigned)(nextword()%g->m);} while (euclid(scale,g->m)!=1);
            compare_group(g,n,scale);
        }
        for (unsigned t=0;t<1000;++t) {
            uint64_t v=nextword();
            assert(mod_group(v,g)==v%g->m); ++reductions;
        }
        const uint64_t end[]={0,1,g->m-1,g->m,g->m+1,UINT32_MAX,UINT64_MAX-1,UINT64_MAX};
        for (unsigned t=0;t<sizeof(end)/sizeof(*end);++t) {
            assert(mod_group(end[t],g)==end[t]%g->m); ++reductions;
        }
    }
}

static void interval_index(void)
{
    uint32_t list[]={0,1,62,63,64,65,127,128,4094,4095,4096,4097,8191,32768,46188};
    unsigned count=sizeof(list)/sizeof(*list);
    Bits bits={0};
    for (unsigned i=0;i<count;++i) {
        unsigned x=list[i],w=x/64;
        bits.word[w]|=UINT64_C(1)<<(x%64);
        bits.summary[w/64]|=UINT64_C(1)<<(w%64);
    }
    for (unsigned l=0;l<count;++l) for (unsigned r=l;r<count;++r) {
        for (unsigned lo=0;lo<2;++lo) for (unsigned hi=0;hi<2;++hi) {
            unsigned a=list[l]+lo,b=list[r]+hi;
            unsigned want=0;
            for (unsigned i=0;i<count;++i) want+=list[i]>=a && list[i]<b;
            for (unsigned mode=0;mode<2;++mode) {
                CrtStats stats={0};
                Scan scan={1009,4036,2000000,&stats}; /* above the largest possible factor sum */
                assert(!interval(&scan,list,count,mode ? &bits : NULL,a,b,3,7));
                assert(stats.roots==want && stats.candidates==want);
            }
            ++intervals;
        }
    }
    uint64_t p=1009,q=1000003;
    for (unsigned i=0;i<count;++i) for (unsigned mode=0;mode<2;++mode) {
        CrtStats stats={0};
        uint64_t off=3+7*list[i];
        Scan scan={(CrtWord)p*q,4*(CrtWord)p*q,p+q-off,&stats};
        assert(interval(&scan,list,count,mode ? &bits : NULL,0,46189,3,7)==p);
        assert(stats.offset==off && stats.roots==i+1);
        ++intervals;
    }
}

static void periodic_words(void)
{
    for (unsigned g=0;g<2;++g) for (unsigned h=0;h<2;++h) {
        Period *p=&periods[g][h];
        unsigned m=p->m,w=groups[2*g].m;
        assert((uint64_t)p->inv*w%m==1 && p->step==64%m);
        uint8_t *allowed=calloc((size_t)m*m,1);
        assert(allowed);
        for (unsigned x=1;x<m;++x) if (euclid(x,m)==1)
            for (unsigned y=1;y<m;++y) if (euclid(y,m)==1)
                allowed[(size_t)(x*y%m)*m+(x+y)%m]=1;
        for (unsigned n=1;n<m;++n) if (euclid(n,m)==1) {
            const uint64_t *bits=p->rows+(size_t)n*p->words;
            for (unsigned z=0;z<m;++z) {
                uint64_t want=0;
                for (unsigned j=0;j<64;++j) {
                    unsigned a=(uint64_t)w*(z+j)%m;
                    if (allowed[(size_t)n*m+a]) want|=UINT64_C(1)<<j;
                }
                assert(slice(bits,z)==want);
                ++period_words;
            }
        }
        free(allowed);
    }
}

static unsigned prime(unsigned n)
{
    if (n<2) return 0;
    for (unsigned p=2;p<=n/p;++p) if (n%p==0) return 0;
    return 1;
}

/* Enumerate every integer a by its own independent local-product membership;
   on a prime n this counts every native exact-square test, even near wraps. */
static uint64_t count_admissible(CrtWord n,uint64_t start,uint32_t terms)
{
    unsigned begin=terms<=65536 ? 0 : 2;
    const Group *w=&groups[begin],*v=w+1;
    unsigned nw=(unsigned)(n%w->m),nv=(unsigned)(n%v->m);
    unsigned h=(unsigned)(start%w->m),t=(unsigned)(start%v->m);
    uint64_t count=0;
    for (unsigned i=0;i<terms;++i) {
        count+=admissible(w,nw,h) && admissible(v,nv,t);
        if (++h==w->m) h=0;
        if (++t==v->m) t=0;
    }
    return count;
}

/* p and q are independently certified prime labels for semiprime fixtures.
   q=0 denotes a small prime n. */
static void search(CrtWord n,uint64_t p,uint64_t q,uint32_t terms,int count_it)
{
    assert(terms && terms<=(1u<<27) && (!q || ((CrtWord)p*q==n && p<=q)));
    unsigned group=terms<=65536 ? 0 : 2;
    const Group *w=&groups[group],*v=w+1;
    unsigned c=euclid((unsigned)(n%w->m),w->m);
    if (c==1) c=euclid((unsigned)(n%v->m),v->m);
    uint64_t root=integer_root(4*n);
    uint64_t start=root+((CrtWord)root*root!=4*n);
    uint64_t target=q ? p+q-start : UINT64_MAX;
    int first=c==1 && target<terms;
    int direct=c!=1 && q;
    uint64_t ref=0;
    if (c==1 && !first && count_it) {
        ref=count_admissible(n,start,terms); ++counted; actual_candidates+=ref;
    }
    for (unsigned k=0;k<CRT_CHECK_METHODS;++k) {
        CrtStats s;
        CrtWord d=crt_split(n,terms,k,&s);
        assert((!!d)==(first || direct) && (!d || (d>1 && d<n && n%d==0)));
        assert(!q || !d || d==p || d==q);
        if (first) assert(d==p && s.offset==target);
        else assert(s.offset==UINT32_MAX);
        if (c!=1) assert(!s.roots && !s.candidates);
        if (c==1 && !first && count_it) assert(s.roots==ref && s.candidates==ref);
    }
    ++inputs;
    if (first) ++hits; else if (direct) ++direct_hits; else ++misses;
}

static void wrap_case(unsigned group)
{
    const Group *w=groups+group,*v=w+1;
    unsigned p=101,q=1;
    for (unsigned a=2;;a+=2) {
        q=a*v->m-p;
        if (prime(q) && q>3*w->m && euclid(p*q,w->m)==1) break;
    }
    CrtWord n=(CrtWord)p*q;
    uint64_t root=integer_root(4*n),start=root+((CrtWord)root*root!=4*n);
    uint64_t target=(uint64_t)p+q-start;
    assert(target>w->m && (target+1<=65536)==(group==0) && target<(1u<<27));
    /* The positive point lies at transformed right index zero, after at least
       one step along its left progression. The search must wrap to find it. */
    assert((p+q)%v->m==0);
    search(n,p,q,(uint32_t)target,1);
    search(n,p,q,(uint32_t)target+1,0);
    ++wrap_hits;
}

static void manifest(const char *path)
{
    FILE *f=fopen(path,"r"); assert(f);
    char line[512]; assert(fgets(line,sizeof(line),f));
    unsigned rows=0;
    while (fgets(line,sizeof(line),f)) {
        unsigned seed,id,bits; uint64_t p,q; char hex[40];
        assert(sscanf(line,"%u %u %u %39s %" SCNx64 " %" SCNx64,&seed,&id,&bits,hex,&p,&q)==6);
        assert(bits>=72 && bits<=104 && p<q);
        CrtWord n=0;
        for (const char *s=hex;*s;++s) {
            unsigned z=(unsigned)(*s>='a' ? *s-'a'+10 : *s-'0');
            assert(z<16); n=n*16+z;
        }
        assert(n==(CrtWord)p*q && n>>(bits-1)==1);
        search(n,p,q,257,id%16==0);
        search(n,p,q,65536,id%32==0);
        search(n,p,q,65537,id%32==0);
        search(n,p,q,1u<<20,0);
        if (rows%37==0) search(n,p,q,1u<<27,0);
        uint64_t root=integer_root(4*n),start=root+((CrtWord)root*root!=4*n);
        uint64_t target=p+q-start;
        if (target && target<(1u<<27)) {
            search(n,p,q,(uint32_t)target,0);
            search(n,p,q,(uint32_t)target+1,0);
        }
        ++rows;
    }
    assert(!ferror(f) && rows==396);
    fclose(f);
}

int main(int argc,char **argv)
{
    if (argc!=2) return 2;
    size_t bytes=crt_init();
    assert(crt_init()==bytes);
    local_tables(); group_tables(); interval_index(); periodic_words();
    for (unsigned n=3;n<400;n+=2) {
        if (!prime(n)) continue;
        search(n,n,0,1025,1);
        for (unsigned q=n+2;q<400;q+=2) if (prime(q)) {
            CrtWord prod=(CrtWord)n*q;
            uint64_t s=integer_root(4*prod-1)+1,off=n+q-s;
            if (off) search(prod,n,q,(uint32_t)off,1);
            search(prod,n,q,(uint32_t)off+1,0);
        }
    }
    wrap_case(0); wrap_case(2);
    manifest(argv[1]);
    crt_clear();
    assert(crt_init()==bytes); crt_clear(); crt_clear();
    printf("methods\t%u\nshared_bytes\t%zu\nlocal_units\t%" PRIu64 "\nlocal_membership_cells\t%" PRIu64
           "\nunit_scale_cells\t%" PRIu64 "\ngroup_lists\t%" PRIu64 "\ngroup_membership_cells\t%" PRIu64 "\nreciprocal_reductions\t%" PRIu64
           "\nindexed_interval_cases\t%" PRIu64 "\nperiod_slice_words\t%" PRIu64 "\nsearch_cases\t%" PRIu64 "\nmethod_decisions\t%" PRIu64
           "\nsquare_splits\t%" PRIu64 "\ndirect_splits\t%" PRIu64 "\nexhaustions\t%" PRIu64
           "\nindependent_candidate_counts\t%" PRIu64 "\ncandidates_in_counted_exhaustions\t%" PRIu64
           "\nexplicit_wrap_witnesses\t%" PRIu64 "\n",CRT_CHECK_METHODS,bytes,local_n,local_cells,scale_cells,group_n,group_cells,
           reductions,intervals,period_words,inputs,inputs*CRT_CHECK_METHODS,hits,direct_hits,misses,counted,actual_candidates,wrap_hits);
}
