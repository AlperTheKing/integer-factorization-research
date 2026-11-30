#ifndef QS_CHECKPOINT_H
#define QS_CHECKPOINT_H
#include <gmp.h>
#include <stdint.h>
typedef struct {
    uint64_t begin_ns, block_ns, before_block, positions;
    uint32_t gained, pairs, stored, target, candidates, b1, curves;
    int seen, tried, hit;
    double threshold;
    char mode;
} checkpoint_t;
/* The diagnostic fixes one software thread and completes one input at a time. */
extern checkpoint_t qc;
extern mpz_t qc_factor;
uint64_t qc_clock(void);
int checkpoint_choose(uint8_t mode, uint32_t rows, uint64_t positions, double threshold, uint64_t word);
int qc_extra(mpz_ptr factor, mpz_srcptr n);
#endif
