#ifndef SMOOTH_TREE_H
#define SMOOTH_TREE_H
#include <gmp.h>
#include <stddef.h>
#include <stdint.h>

/* Single-threaded reusable workspace. Exponents must fit uint16_t.
   tree_owned_bytes includes owned GMP limb capacity, excluding allocator
   overhead, caller outputs and GMP's internal temporaries. */
void tree_init(void);
void tree_clear(void);
size_t tree_owned_bytes(void);
void tree_factor(uint16_t exp[168], mpz_t residual, const mpz_t input);
#endif
