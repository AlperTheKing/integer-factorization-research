#include "bench.h"
#include <stdio.h>

int main(void)
{
    const Word p=UINT64_C(4294967291), q=UINT64_C(68719476731);
    const Word inputs[]={1,2,3,((Word)1<<103),p*p*p,q*q,65537*(p*p),p*q,
                         (Word)65537*65537*65537*65537*65537*65537,((Word)1<<89)-1};
    service_init();
    for (unsigned i=0; i<sizeof(inputs)/sizeof(*inputs); ++i) {
        Factors expected={0};
        back_factor(inputs[i],&expected,1);
        for (unsigned m=0; m<FORM_METHODS; ++m) {
            Factors got={0};
            service(inputs[i],&got,m);
            if (got.count != expected.count) abort();
            for (unsigned j=0; j<expected.count; ++j) {
                unsigned k=0;
                while (k<got.count && got.prime[k]!=expected.prime[j]) ++k;
                if (k==got.count || got.exp[k]!=expected.exp[j]) abort();
            }
        }
    }
    service_clear();
    printf("Checked %u decisions on ten exact PARI fixtures.\n",10*FORM_METHODS);
}
