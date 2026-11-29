#include "../batch104/experiment.h"
#include <stdio.h>
void service(Word n, Factors *out, unsigned method);
void service_init(void);
void service_clear(void);

int main(void)
{
    const Word p=UINT64_C(4294967291), q=UINT64_C(68719476731);
    const Word inputs[]={1,2,3,((Word)1<<103),p*p*p,q*q,65537*(p*p),p*q,
                         (Word)65537*65537*65537*65537*65537*65537,((Word)1<<89)-1};
    service_init();
    for (size_t i=0; i<sizeof(inputs)/sizeof(*inputs); ++i) {
        Factors expected={0};
        back_factor(inputs[i],&expected,1);
        for (unsigned m=0; m<12; ++m) {
            Factors got={0};
            service(inputs[i],&got,m);
            if (got.count!=expected.count) abort();
            for (unsigned j=0; j<expected.count; ++j) {
                unsigned k=0;
                while (k<got.count && got.prime[k]!=expected.prime[j]) ++k;
                if (k==got.count || got.exp[k]!=expected.exp[j]) abort();
            }
        }
    }
    service_clear();
    puts("Checked all 12 services on ten edge fixtures against exact PARI factorization.");
}
