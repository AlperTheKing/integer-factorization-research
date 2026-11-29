/* Untimed fixtures and standalone stream adapter for the scalar collector. */
#include "fused.h"
#include <assert.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    unsigned poly,survivors,negative,length,residual;
    FusedWord x;
    unsigned indices[160];
} Native;

static FusedWord hex_word(const char *s)
{
    FusedWord x=0;
    for (;*s;++s) {
        assert((*s>='0' && *s<='9') || (*s>='a' && *s<='f'));
        x=(x<<4)+(unsigned)(*s<='9' ? *s-'0' : *s-'a'+10);
    }
    return x;
}

static void small(void)
{
    const unsigned base[]={3,2,5,19,23}, threes[]={0,0};
    assert(!fused_begin(77,1,base,5,0,0));
    assert(!fused_row(3,0,threes,2,1));
    assert(fused_row(25,0,threes,2,1)==11);
    assert(!fused_begin(65,1,base,5,0,1));
    assert(!fused_row(8,1,NULL,0,1));
    assert(fused_row(18,1,NULL,0,1)==13);
    assert(!fused_begin(77,1,base,4,0,0));
    assert(!fused_row(10,0,NULL,0,23));
    assert(!fused_row(10,0,NULL,0,23));
    assert(fused_row(32,0,NULL,0,23)==11);
    assert(fused_sieve_rows()==3 && !fused_seed_rows() && !fused_seed_steps());
    unsigned broad[241],z=0;
    for (unsigned p=2;z<241;++p) {
        unsigned i;
        for (i=2;i*i<=p && p%i;++i) {}
        if (i*i>p) broad[z++]=p;
    }
    unsigned mixed=0;
    for (unsigned j=65;j<241;++j) {
        unsigned p=broad[j],first=0;
        assert(!fused_begin(77,1,broad,241,0,0));
        for (unsigned x=1;x<77;++x) {
            if ((x*x)%77!=p%77) continue;
            if (!first) { first=x; assert(!fused_row(x,0,&j,1,1)); }
            else {
                FusedWord d=fused_row(x,0,&j,1,1);
                if (d) {assert(d==7 || d==11); ++mixed; break;}
            }
        }
    }
    assert(mixed>20);
    unsigned hits=0, misses=0;
    for (unsigned p=37;p<=61;p+=2) for (unsigned q=67;q<=91;q+=2) {
        unsigned n=p*q;
        for (unsigned h=0;h<2;++h) {
            if (h && n%4!=1) continue;
            FusedWord d=fused_begin(n,1,base,5,32,h);
            assert(!d || (d>1 && d<n && n%d==0));
            if (d) ++hits; else ++misses;
        }
    }
    assert(hits && misses); fused_end();
    puts("Explicit repeated exponent, sign, duplicate and repeated-cofactor checks passed.");
    printf("High-column dependency fixtures %u; short continued-fraction hits/misses %u/%u.\n",mixed,hits,misses);
}

static void replay(void)
{
    static const unsigned caps[]={0,64,256,1024,4096,16384};
    char hex[40],hx[40];
    unsigned k,np,nr;
    puts("n_hex\tfamily\tcap\tsource\tseed_steps\tseed_rows\tsieve_rows\tpoly\tsurvivors\tdivisor_hex\tbytes");
    while (scanf("%39s %u %u %u",hex,&k,&np,&nr)==4) {
        FusedWord n=hex_word(hex);
        unsigned *primes=calloc(np,sizeof(*primes));
        Native *rows=calloc(nr,sizeof(*rows));
        assert(primes && rows);
        for (unsigned j=0;j<np;++j) assert(scanf("%u",&primes[j])==1);
        for (unsigned i=0;i<nr;++i) {
            Native *r=rows+i;
            assert(scanf("%u %u %39s %u %u %u",&r->poly,&r->survivors,hx,&r->negative,
                         &r->residual,&r->length)==6 && r->length<=160);
            r->x=hex_word(hx);
            for (unsigned j=0;j<r->length;++j) assert(scanf("%u",&r->indices[j])==1);
        }
        for (unsigned h=0;h<2;++h) for (unsigned j=0;j<6;++j) {
            FusedWord d=fused_begin(n,k,primes,np,caps[j],h);
            unsigned poly=0,surv=0;
            for (unsigned i=0;!d && i<nr;++i) {
                Native *r=rows+i;
                d=fused_row(r->x,r->negative,r->indices,r->length,r->residual);
                poly=r->poly; surv=r->survivors;
            }
            assert(d>1 && d<n && n%d==0 && d<=UINT64_MAX);
            printf("%s\t%s\t%u\t%s\t%u\t%u\t%u\t%u\t%u\t%" PRIx64 "\t%zu\n",
                   hex,h?"half":"integer",caps[j],poly?"sieve":"cf",fused_seed_steps(),
                   fused_seed_rows(),fused_sieve_rows(),poly,surv,(uint64_t)d,fused_workspace_bytes());
        }
        free(primes); free(rows);
    }
    fused_end();
}

int main(int argc,char **argv)
{
    if (argc==2 && !strcmp(argv[1],"replay")) replay();
    else if (argc==1) small();
    else return 2;
    return 0;
}
