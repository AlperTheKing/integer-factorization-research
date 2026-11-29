#include "paired.h"
unsigned pair_mode, pair_counting, pair_original;
uint8_t pair_mask[8192];
PairStats pair_stats;
#ifdef PAIR_REFINED
unsigned pair_cap, pair_bits, pair_recip;
#endif
