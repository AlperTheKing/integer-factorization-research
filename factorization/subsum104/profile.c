/* Input: seed population input_id n_hex rough_hex. A zero rough value means
   the initial candidate never reaches a two-word composite. */
#define _POSIX_C_SOURCE 200809L
#include "subsum.h"
#include <inttypes.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#ifdef __APPLE__
#include <mach/mach_time.h>
static mach_timebase_info_data_t scale;
static uint64_t ticks(void) { return mach_absolute_time(); }
static uint64_t ns(uint64_t ticks) { return (uint64_t)((Word)ticks * scale.numer / scale.denom); }
#else
static uint64_t ticks(void)
{
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t)) abort();
    return (uint64_t)t.tv_sec * UINT64_C(1000000000) + (uint64_t)t.tv_nsec;
}
static uint64_t ns(uint64_t ticks) { return ticks; }
#endif

static Word hex_word(const char *s)
{
    Word n = 0;
    if (!*s || strlen(s) > 26) abort();
    for (; *s; ++s) {
        unsigned d;
        if (*s >= '0' && *s <= '9') d = (unsigned)(*s - '0');
        else if (*s >= 'a' && *s <= 'f') d = (unsigned)(*s - 'a') + 10;
        else if (*s >= 'A' && *s <= 'F') d = (unsigned)(*s - 'A') + 10;
        else abort();
        n = n*16 + d;
    }
    return n;
}

static void put_hex(Word n)
{
    if (n >> 64) printf("%" PRIx64 "%016" PRIx64, (uint64_t)(n >> 64), (uint64_t)n);
    else printf("%" PRIx64, (uint64_t)n);
}

typedef struct { uint64_t seed; char panel[16]; size_t id; Word n, rough; } Input;

static void emit(const Input *in, const char *kind, int mode, unsigned limit,
                 uint64_t cached, uint64_t plain, uint64_t search, Word d, SssStats st)
{
    if (d && (d <= 1 || d >= in->rough || in->rough % d)) abort();
    printf("%s\t%" PRIu64 "\t%s\t%zu\t", kind, in->seed, in->panel, in->id);
    put_hex(in->n); putchar('\t'); put_hex(in->rough);
    printf("\t%d\t%u\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t", mode, limit, cached, plain, search);
    put_hex(d);
    printf("\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64
           "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\n",
           st.draws, st.progressions, st.candidates, st.full, st.partial,
           st.duplicates, st.pairs, st.dependencies, st.capacity_drops);
}

static void check_base(const SssBase *b)
{
    Word s = b->ceil_root;
    if (s*s < b->n || (s-1)*(s-1) >= b->n || b->p[0] != 2) abort();
    for (unsigned i = 0; i < SSS_FB; ++i) {
        unsigned p = b->p[i], x = b->root[i];
        if (p < 2 || x >= p || (i && p <= b->p[i-1])) abort();
        for (unsigned t = 2; t <= p/t; ++t) if (p % t == 0) abort();
        uint64_t z = ((uint64_t)(s % p) + x) % p;
        if (z*z % p != b->n % p) abort();
        uint64_t other = (2u*(uint64_t)p - (uint64_t)(s % p) - z) % p;
        if (other < x) abort();
    }
}

static void profile(const Input *in, SssRelations *relations)
{
    if (!in->rough) {
        emit(in, "skip", -1, 0, 0, 0, 0, 0, (SssStats){0});
        return;
    }
    if (in->rough <= UINT64_MAX || !(in->rough & 1) || in->n % in->rough) abort();
    SssBase base[2] = {0};
    Word ds[2];
    uint64_t elapsed[2];
    for (unsigned i = 0; i < 2; ++i) {
        unsigned j = (unsigned)(in->seed + in->id + i) % 2;
        uint64_t start = ticks();
        ds[j] = j ? sss_cached_base(&base[j], in->rough) : sss_base(&base[j], in->rough);
        elapsed[j] = ns(ticks() - start);
    }
    if (ds[0] != ds[1] || base[0].n != base[1].n || base[0].ceil_root != base[1].ceil_root ||
        memcmp(base[0].p, base[1].p, sizeof(base[0].p)) ||
        memcmp(base[0].root, base[1].root, sizeof(base[0].root))) abort();
    if (!ds[0]) check_base(&base[1]);
    emit(in, "base", -1, 0, elapsed[1], elapsed[0], 0, ds[0], (SssStats){0});

    static const unsigned limits[] = {1, 8, 64};
    unsigned budgets = strcmp(in->panel, "two-prime") ? 2u : 3u;
    for (unsigned i = 0; i < budgets; ++i) {
        unsigned budget = (unsigned)((in->seed + in->id + i) % budgets);
        for (unsigned j = 0; j < 4; ++j) {
            unsigned mode = (unsigned)(in->seed + in->id + budget + j) % 4;
            SssStats st = {0};
            Word d = ds[0];
            uint64_t cost = 0;
            if (!d) {
                uint64_t start = ticks();
                sss_relations_reset(relations, &base[1], &st);
                d = sss_generate(&base[1], mode, limits[budget], &st, sss_relation, relations);
                cost = ns(ticks() - start);
            }
            emit(in, "search", (int)mode, limits[budget], 0, 0, cost, d, st);
        }
    }
}

int main(void)
{
#ifdef __APPLE__
    if (mach_timebase_info(&scale) != KERN_SUCCESS || !scale.denom) abort();
#endif
    uint64_t start = ticks();
    size_t cache = sss_cache_init();
    uint64_t cache_ns = ns(ticks()-start);
    SssRelations *relations = sss_relations_new();
    if (!relations) abort();
    printf("# cache_init_ns=%" PRIu64 " cache_bytes=%zu collector_bytes=%zu\n",
           cache_ns, cache, sss_relations_bytes());
    puts("kind\tseed\tpanel\tinput_id\tn_hex\trough_hex\tmode\tdraw_limit\tcached_base_ns\tplain_base_ns\t"
         "search_ns\tdivisor_hex\tdraws\tprogressions\tcandidates\tfull\tpartial\tduplicates\tpairs\tdependencies\tcapacity_drops");
    char line[192];
    unsigned long long count = 0;
    while (fgets(line, sizeof(line), stdin)) {
        Input in;
        char n[28], rough[28], extra;
        if (sscanf(line, "%" SCNu64 " %15s %zu %27s %27s %c", &in.seed, in.panel, &in.id, n, rough, &extra) != 5)
            abort();
        if (strcmp(in.panel,"uniform") && strcmp(in.panel,"two-prime") && strcmp(in.panel,"three-prime")) abort();
        in.n = hex_word(n); in.rough = hex_word(rough);
        if (in.n < (Word)1 << 71) abort();
        profile(&in, relations);
        ++count;
        if (!(count % 16)) fflush(stdout);
    }
    if (!count || ferror(stdin)) abort();
    printf("# completed_inputs=%llu\n", count);
    sss_relations_free(relations); sss_cache_clear();
    return fflush(stdout) || ferror(stdout);
}
