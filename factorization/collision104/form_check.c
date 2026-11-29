#include "form.h"
#include <assert.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static uint64_t isqrt_independent(FormWord n)
{
    uint64_t result=0;
    for (unsigned b=62;b--;) {
        uint64_t t=result|(UINT64_C(1)<<b);
        if ((FormWord)t*t<=n) result=t;
    }
    return result;
}

static uint64_t small_expected(unsigned n,unsigned terms)
{
    uint64_t limit=isqrt_independent(4*(FormWord)n-1)-1;
    unsigned best=0;
    for (unsigned p=3;p*p<=n;p+=2) if (n%p==0) {
        unsigned d=n/p-p;
        if (d>=limit && d-limit<terms) best=p;
    }
    return best;
}

int main(int argc,char **argv)
{
    if (argc!=2) return 2;
    uint64_t tests=0,real=0,boundaries=0,small_hits=0;
    size_t bytes=form_init();
    assert(bytes==form_init());
    unsigned widths[]={0,1,2,3,4,63,64,65,256,2048};
    for (unsigned n=3;n<20000;n+=2)
        for (size_t i=0;i<sizeof(widths)/sizeof(*widths);++i) {
            uint64_t roots=0;
            uint64_t want=small_expected(n,widths[i]);
            assert(form_split(n,widths[i],&roots)==want);
            ++tests;
            small_hits+=(want!=0);
        }
    FILE *f=fopen(argv[1],"r");
    char line[256],hex[32],panel[20];
    assert(f && fgets(line,sizeof(line),f));
    while (fgets(line,sizeof(line),f)) {
        unsigned seed,id,bits;
        uint64_t p,q;
        assert(sscanf(line,"%u %u %u %31s %" SCNx64 " %" SCNx64 " %19s",
                      &seed,&id,&bits,hex,&p,&q,panel)==7);
        assert(p<q && bits>=72 && bits<=104);
        FormWord n=(FormWord)p*q;
        uint64_t start=isqrt_independent(4*n-1)-1,d=q-p;
        for (size_t i=0;i<sizeof(widths)/sizeof(*widths);++i)
            assert(form_split(n,widths[i],NULL)==(d>=start && d-start<widths[i] ? p : 0));
        if (d>=start && d-start<2048) {
            unsigned j=(unsigned)(d-start);
            assert(!form_split(n,j,NULL) && form_split(n,j+1,NULL)==p);
            ++boundaries;
        }
        ++real;
    }
    assert(feof(f) && !ferror(f) && !fclose(f) && real==330);
    printf("shared_bytes=%zu small_checks=%" PRIu64 " small_splits=%" PRIu64
           " manifest_inputs=%" PRIu64 " exact_boundaries=%" PRIu64 "\n",
           bytes,tests,small_hits,real,boundaries);
}
