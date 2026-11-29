#ifndef ASAL_FUSED_BENCH_HOOK_H
#define ASAL_FUSED_BENCH_HOOK_H
#include <stdio.h>
#include <gmp.h>
#include <stdint.h>
#include "fused.h"
extern unsigned fb_enabled,fb_attempts,fb_polys,fb_k;
extern FusedWord fb_divisor;
int fb_start(const mpz_t n,unsigned k,const unsigned *primes,unsigned count);
int fb_accept(FusedWord x,const uint16_t *exps,unsigned residual);
#endif
