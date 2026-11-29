#include "stride.h"
#include <inttypes.h>
#include <stdio.h>
int main(void)
{
    uint64_t checks=0;
    for (unsigned shift=1;shift<=4;++shift) {
        unsigned step=1u<<shift;
        for (unsigned p=3;p<1000;p+=2) for (unsigned r=0;r<step;++r) for (unsigned u=0;u<p;++u) {
            unsigned t=stride_root(u,p,r,shift);
            if (t>=p || (step*t+r)%p!=u) abort();
            ++checks;
        }
    }
    unsigned cases=0;
    for (unsigned a=1;a<32;a+=2) for (unsigned b=0;b<32;++b)
        for (unsigned kn=1;kn<32;kn+=8) for (unsigned disp=0;disp<16;++disp) {
            unsigned c=0;
            while (((a*c+kn-b*b)&31)!=0) ++c;
            for (unsigned level=3;level<=5;++level) {
                StrideLanes lanes=stride_classes(a,2*b,c,disp,level,0);
                unsigned step=1u<<lanes.shift,mask=(1u<<level)-1;
                for (unsigned i=0;i<64;++i) {
                    uint32_t x=i-disp;
                    int expect=(((a*x+2*b)*x+c)&mask)==0;
                    int hit=(i%step==lanes.r[0]) || (lanes.count==2 && i%step==lanes.r[1]);
                    if (expect!=hit) abort();
                }
                ++cases;
            }
        }
    printf("independent root congruences=%" PRIu64 " dyadic patterns=%u status=pass\n",checks,cases);
    return 0;
}
