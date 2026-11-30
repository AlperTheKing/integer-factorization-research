/* Binary format for read-only GMP primorial limbs on a compatible LP64 host. */
#ifndef MAPPED_PRIME_TABLE_H
#define MAPPED_PRIME_TABLE_H
#include <gmp.h>
#include <stdint.h>
#include <stddef.h>
#include <string.h>

enum { LEVELS = 6 };
static const uint64_t prime_bound = (UINT64_C(1) << 28) - 1;
static const unsigned level_bits[LEVELS] = {8, 12, 16, 20, 24, 28};
static const unsigned char table_magic[8] = {'P','R','I','M','2','8','M','1'};

struct disk_entry {
    uint64_t limit, offset, limbs;
};
struct disk_header {
    unsigned char magic[8];
    uint64_t version, endian, limb_bits, limb_bytes, count, bytes;
    struct disk_entry entries[LEVELS];
};

_Static_assert(GMP_NUMB_BITS==64 && GMP_NAIL_BITS==0 && sizeof(mp_limb_t)==8,
               "a native table uses 64-bit GMP limbs without nails");
_Static_assert(sizeof(struct disk_entry)==24 && sizeof(struct disk_header)==200,
               "unexpected table header padding");

static uint64_t level_limit(unsigned i)
{
    uint64_t limit = UINT64_C(1) << level_bits[i];
    return limit < prime_bound ? limit : prime_bound;
}
#endif
