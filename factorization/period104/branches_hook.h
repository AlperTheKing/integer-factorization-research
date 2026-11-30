#include <stdint.h>
#include <stdlib.h>
#include <string.h>

extern unsigned period_cap;
void *pr_period_new(void);
void pr_period_free(void *);
void pr_period_reset(void *);
uint32_t pr_period_paint(void *, uint8_t *, uint32_t, const uint16_t *,
                         const uint16_t *, const uint8_t *, uint32_t, uint32_t, uint32_t);

#ifdef PERIOD_AUDIT
extern uint64_t period_polys, period_bytes, period_bundled, period_used;
#endif
