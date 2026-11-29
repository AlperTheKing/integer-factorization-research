#include "factor24.h"

#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

/*
 * If w is coprime to 30 and P is its largest prime factor, the dictionary
 * stores c = w/P. A possible c > 1 satisfies c * largest_prime(c) < 2^24.
 * Conversely, that product realizes c. These capacities enumerate exactly
 * that set, including c = 1, and the factor lists with multiplicity.
 */
_Static_assert(F24_LIMIT == (1u << 24), "dictionary capacities assume a 24-bit domain");

enum {
    cofactor_capacity = 9130,
    factor_capacity = 25153,
    /* c <= (2^24 - 1)/7; reserve eight residues per block of thirty. */
    construction_slots = (((F24_LIMIT - 1) / 7) / 30 + 1) * 8
};

struct cofactor_entry {
    uint32_t inverse;
    uint16_t first_factor;
    uint8_t length;
};

static uint16_t *word_ids;
static struct cofactor_entry entries[cofactor_capacity];
static uint16_t factor_pool[factor_capacity];

size_t cofactor_bytes(void)
{
    return wheel_slots() * sizeof(*word_ids) + sizeof(entries) + sizeof(factor_pool);
}

size_t cofactor_peak_bytes(void)
{
    return cofactor_bytes() + construction_slots * sizeof(uint16_t)
           + cofactor_capacity * sizeof(uint32_t);
}

static void construction_error(const char *message)
{
    fprintf(stderr, "word24 cofactor: %s\n", message);
    abort();
}

void cofactor_init(void)
{
    if (word_ids != NULL)
        return;

    const size_t slots = wheel_slots();
    word_ids = calloc(slots, sizeof(*word_ids));
    if (word_ids == NULL)
        construction_error("cannot allocate the wheel table");
    build_wheel_spf(word_ids);

    uint16_t *id_for_value = calloc(construction_slots, sizeof(*id_for_value));
    uint32_t *values = malloc(cofactor_capacity * sizeof(*values));
    if (id_for_value == NULL || values == NULL)
        construction_error("cannot allocate construction buffers");

    size_t used_ids = 1;
    size_t used_factors = 0;
    entries[0].inverse = 1;
    values[0] = 1;
    for (size_t i = 1; i < slots; ++i) {
        const uint32_t p = word_ids[i];
        if (p == 0)
            continue; /* A prime already has the ID for cofactor 1. */

        const uint32_t w = wheel_value(i);
        const uint32_t m = w / p;
        /* Since p is least, m has the same largest prime factor as w.
         * The table entry for m < w has already been converted to its ID. */
        const uint16_t previous = word_ids[wheel_index(m)];
        const uint32_t c = values[previous] * p;
        const size_t slot = wheel_index(c);
        uint16_t id = id_for_value[slot];
        if (id == 0) {
            const struct cofactor_entry *tail = &entries[previous];
            const unsigned length = tail->length + 1u;
            if (used_ids >= cofactor_capacity || length > factor_capacity - used_factors)
                construction_error("dictionary exceeded its enumerated capacity");

            id = (uint16_t)used_ids++;
            id_for_value[slot] = id;
            values[id] = c;
            entries[id].inverse = odd_inverse(c);
            entries[id].length = (uint8_t)length;
            entries[id].first_factor = (uint16_t)used_factors;
            factor_pool[used_factors++] = (uint16_t)p;
            for (unsigned j = 0; j < tail->length; ++j)
                factor_pool[used_factors++] = factor_pool[tail->first_factor + j];
        }
        word_ids[i] = id;
    }
    if (used_ids != cofactor_capacity || used_factors != factor_capacity)
        construction_error("dictionary count disagrees with the 24-bit domain");
    free(values);
    free(id_for_value);
}

void cofactor_run(uint32_t n, uint32_t *out, unsigned *count)
{
    const uint32_t w = peel235(n, out, count);
    if (w == 1)
        return;

    const uint16_t id = word_ids[wheel_index(w)];
    unsigned length = *count;
    if (id == 0) {
        out[length++] = w;
    } else {
        const struct cofactor_entry *entry = &entries[id];
        for (unsigned j = 0; j < entry->length; ++j)
            out[length++] = factor_pool[entry->first_factor + j];
        /* w/c is exact and fits in 32 bits, so modular multiplication
         * by the inverse of odd c gives the ordinary integer quotient. */
        out[length++] = w * entry->inverse;
    }
    *count = length;
}
