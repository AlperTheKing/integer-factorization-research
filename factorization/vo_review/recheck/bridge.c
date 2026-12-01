#include "vo_siqs128.h"
#include <stdlib.h>
#include <time.h>
extern int a4pair_verdict(uint64_t,uint64_t);
static uint64_t now_ns(void) {
    struct timespec t;
    if(clock_gettime(CLOCK_MONOTONIC,&t)) abort();
    return (uint64_t)t.tv_sec*1000000000ULL+(uint64_t)t.tv_nsec;
}
void probe(void *ctx,uint64_t hi,uint64_t lo,int timed,vo_stats_t *stats,uint64_t *out) {
    u128 n=((u128)hi<<64)|lo;
    uint64_t start=timed?now_ns():0;
    u128 f=vo_siqs128_factor(ctx,n,stats);
    uint64_t end_extract=timed?now_ns():0;
    if(f<=1||f>=n||n%f) abort();
    u128 g=n/f;
    if(g*f!=n) abort();
    if(g<f){u128 tmp=f;f=g;g=tmp;}
    int vp=a4pair_verdict((uint64_t)(f>>64),(uint64_t)f);
    int vq=a4pair_verdict((uint64_t)(g>>64),(uint64_t)g);
    uint64_t end=timed?now_ns():0;
    out[0]=(uint64_t)f;out[1]=(uint64_t)(f>>64);
    out[2]=(uint64_t)g;out[3]=(uint64_t)(g>>64);
    out[4]=vp;out[5]=vq;out[6]=end_extract-start;out[7]=end-start;
}
