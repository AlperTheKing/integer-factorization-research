// This audit is linked only to the original native helpers and the new arithmetic.
#include <stddef.h>
#include <stdio.h>
#include "vo_siqs208.c"
extern uint32_t character_root(uint32_t,uint32_t,size_t,uint32_t);
extern int32_t character_rank(uint32_t,int,const uint32_t*,const double*,const double*,const double*,double);
int main(void) {
    uint64_t pairs = 0, positive = 0;
    vo_siqs208_global_init();
    for (int gi = 1; gi < g2_num_primes && g2_primes[gi] < 16384; ++gi) {
        uint32_t p = g2_primes[gi];
        for (uint32_t x = 1; x < p; ++x) {
            uint32_t ref = 0;
            if (powmod64_u32(x,(p-1)/2,p)==1) ref=tonelli_shanks32(x,p);
            uint32_t got = character_root(x,p,(size_t)gi,g2_recip[gi]);
            if (got != ref || (got && (uint64_t)got*got%p!=x)) return 1;
            ++pairs;
            positive += got!=0;
        }
    }
    double base[256] = {0};
    for (unsigned k=1;k<256;k+=2) base[k]=QM_DYADIC_D2-0.5*log((double)k);
    uint64_t ranks=0, with_zero=0;
    for (unsigned n=1;n<=8191;n+=2) {
        uint32_t rem[31];
        int any_zero=0;
        for (unsigned j=0;j<31;++j) {
            rem[j]=n%g2_primes[j+1];
            if (rem[j]==0) any_zero=1;
        }
        for (int sign=0;sign<=1;++sign) {
            int ref=choose_multiplier208(u256_from_u64(n),32,sign);
            int got=character_rank(n&7,sign,rem,g2_qm_w+1,g2_qm_d+1,base,DELTA_DEF_NATS);
            if (got!=ref) return 2;
            ++ranks;
            with_zero+=any_zero;
        }
    }
    /* All candidate scores tie, including on zero input characters. Ascending
       k with a strict comparison must select the first admissible signed k. */
    double zeros[256]={0};
    uint32_t ramified[31]={0};
    const int first_positive[4]={1,3,5,7}, first_signed[4]={1,3,-3,-1};
    for (unsigned i=0;i<4;++i) {
        uint32_t mod8=2*i+1;
        if (character_rank(mod8,0,ramified,zeros,zeros,zeros,0)!=first_positive[i]) return 3;
        if (character_rank(mod8,1,ramified,zeros,zeros,zeros,0)!=first_signed[i]) return 3;
    }
    printf("{\"tested_nonzero_residues\":%llu,\"native_oriented_roots\":%llu,"
           "\"rank_checks\":%llu,\"rank_checks_with_ramification\":%llu,\"exact_tie_checks\":8}\n",
           (unsigned long long)pairs,(unsigned long long)positive,
           (unsigned long long)ranks,(unsigned long long)with_zero);
    return 0;
}
