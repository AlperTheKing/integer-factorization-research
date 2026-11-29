#ifndef SUBSUM104_H
#define SUBSUM104_H
#include "../batch104/experiment.h"

enum { SSS_FB = 73, SSS_SMALL = 16, SSS_CHOSEN = 4 };
typedef struct {
    Word n;
    uint64_t ceil_root;
    unsigned p[SSS_FB], root[SSS_FB]; /* root of f(x) mod p, lower of two */
} SssBase;

typedef struct {
    uint64_t draws, progressions, candidates, full, partial;
    uint64_t duplicates, pairs, dependencies, capacity_drops;
} SssStats;

/* signed f(x) = sign * large * product(p[i]^exp[i]); large=1 on full
   relations. source=(ceil_root+x) modulo n. Callback returns a proper divisor
   to stop the search, or zero to continue. Exponents include every factor of m. */
typedef Word (*SssEmit)(void *ctx, Word source, int negative,
                        const uint8_t exp[SSS_FB], unsigned large);

Word sss_base(SssBase *b, Word n);
size_t sss_cache_init(void);
void sss_cache_clear(void);
Word sss_cached_base(SssBase *b, Word n);
uint64_t sss_draw_seed(Word n);
void sss_draw_next(uint64_t *state, unsigned selected[SSS_CHOSEN]);
typedef Word (*SssRootVisit)(void *ctx, unsigned mask, uint64_t m, int64_t center);
Word sss_visit_roots(const SssBase *b, const unsigned selected[SSS_CHOSEN],
                     unsigned mode, SssStats *stats, SssRootVisit visit, void *ctx);
Word sss_all_roots(const SssBase *b, unsigned mode, unsigned draws,
                   SssStats *stats, SssEmit emit, void *ctx);
Word sss_generate(const SssBase *b, unsigned mode, unsigned draws,
                  SssStats *stats, SssEmit emit, void *ctx);
Word sss_valuation_progression(const SssBase *b, uint64_t m, int64_t center,
                              SssStats *stats, SssEmit emit, void *ctx);

typedef struct SssRelations SssRelations;
SssRelations *sss_relations_new(void);
size_t sss_relations_bytes(void);
void sss_relations_reset(SssRelations *r, const SssBase *b, SssStats *stats);
void sss_relations_free(SssRelations *r);
Word sss_relation(void *r, Word source, int negative,
                  const uint8_t exp[SSS_FB], unsigned large);

#endif
