/* Public asymmetric fixtures for rare gcd and singular-coordinate paths. */
#include "service.h"
#include <stdio.h>

int main(void)
{
    const Word q=((Word)1<<89)-1; /* Mersenne prime. */
    const struct {unsigned p,A; int num; unsigned den,stage;} cases[]={
        {3,5,2,1,1}, {5,5,-24,5,1}, {11,9,2,1,1}, {5,5,9,1,2},
        {523,5,2,1,3}, {443,5,5,1,4}, {263,5,3,1,5}, {6203,5,2,1,0}
    };
    for(unsigned i=0;i<sizeof(cases)/sizeof(*cases);++i) {
        Word n=cases[i].p*q;
        TwistResult r=twist_one(n,64,cases[i].A,(Rational){cases[i].num,cases[i].den},NULL);
        if(r.stage!=cases[i].stage || r.d!=(r.stage?cases[i].p:0) || (r.d && n%r.d))return 1;
    }
    puts("Eight fixed setup, stage-one, stride, denominator, collision and miss fixtures passed.");
    return 0;
}
