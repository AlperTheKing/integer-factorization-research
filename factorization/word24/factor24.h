#ifndef FACTOR24_H
#define FACTOR24_H

#include <stddef.h>
#include <stdint.h>

#define F24_LIMIT (1u << 24)
#define F24_COUNT 4

/* Initialize before querying. The input is in [1, F24_LIMIT).
   The caller supplies 24 output slots. Factors are sorted, with multiplicity. */
extern const char *const f24_names[F24_COUNT];
size_t f24_bytes(int method);
size_t f24_peak_bytes(int method);
void f24_init(int method);
void f24_run(int method, uint32_t n, uint32_t *out, unsigned *count);

/* Shared by the 30-wheel implementations. Only index coprime values. */
size_t wheel_slots(void);
size_t wheel_index(uint32_t coprime_value);
uint32_t wheel_value(size_t index);
void build_wheel_spf(uint16_t *table);
uint32_t odd_inverse(uint32_t x);
uint32_t peel235(uint32_t n, uint32_t *out, unsigned *count);
size_t cofactor_bytes(void);
size_t cofactor_peak_bytes(void);
void cofactor_init(void);
void cofactor_run(uint32_t n, uint32_t *out, unsigned *count);

#endif
