#ifndef ASAL_FUSED_H
#define ASAL_FUSED_H
#include <stddef.h>
#include <stdint.h>

typedef unsigned __int128 FusedWord;

/* Scalar experiment, one live attempt. The actual native factor base must
   contain 2 and distinct primes, in the same order used for row indices. */
FusedWord fused_begin(FusedWord n, unsigned k, const unsigned *primes,
                      unsigned nprimes, unsigned cap, unsigned half);
/* Sign is separate; repeat each zero-based prime index by its multiplicity.
   residual is the intact native cofactor (including 1 for a smooth row). */
FusedWord fused_row(FusedWord x, unsigned negative, const unsigned *indices,
                    unsigned count, unsigned residual);
void fused_end(void);
unsigned fused_seed_steps(void);
unsigned fused_seed_rows(void);
unsigned fused_sieve_rows(void);
size_t fused_workspace_bytes(void);

#ifdef FUSED_SEED_TRACE
void fused_seed_observe(unsigned step,FusedWord x,int negative,
                        uint64_t magnitude,unsigned residual);
#endif
#endif
