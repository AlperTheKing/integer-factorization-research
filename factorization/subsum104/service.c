#define _POSIX_C_SOURCE 200809L
#include "subsum.h"
#include <inttypes.h>
#include <stdio.h>
#include <time.h>
#ifdef PORTFOLIO_ROOTS
#include "roots_policy.h"
#endif

static SssRelations *relations;
static const char *const names[] = {
    "FLINT", "PARI", "direct-KMPQS", "YAFU-size-KMPQS", "Edwards-default-KMPQS", "width-prefix",
#ifdef PORTFOLIO_ROOTS
    "valuation-16", "valuation-48", "valuation-80", "all-CRT-48", "all-CRT-81", "pooled-relations"
#else
    "sss-original-1", "sss-centered-1", "sss-strip-1", "sss-valuation-1",
    "sss-original-8", "sss-centered-8", "sss-strip-8", "sss-valuation-8"
#endif
};

static uint64_t now(void)
{
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t)) abort();
    return (uint64_t)t.tv_sec*UINT64_C(1000000000) + (uint64_t)t.tv_nsec;
}

void service_init(void)
{
    uint64_t start = now();
    back_init();
    uint64_t native = now();
    batch_init();
    uint64_t tree = now();
    qs_init();
    uint64_t qs = now();
    size_t table = sss_cache_init();
    relations = sss_relations_new();
    printf("# setup_wall_ns native=%" PRIu64 " tree=%" PRIu64 " kmpqs=%" PRIu64
           " sss=%" PRIu64 " tree_bytes=%zu root_table_bytes=%zu relation_bytes=%zu\n",
           native-start, tree-native, qs-tree, now()-qs, batch_owned_bytes(), table, sss_relations_bytes());
}

void service_clear(void)
{
    sss_relations_free(relations);
    sss_cache_clear();
    qs_clear();
    batch_clear();
    back_clear();
}

const char *service_name(unsigned method)
{
    if (method >= sizeof(names)/sizeof(*names)) abort();
    return names[method];
}

void portfolio_rough(Word n, Factors *out, unsigned branch)
{
    if (n <= UINT64_MAX || ecm_rough_prime(n)) {
        if (n <= UINT64_MAX) ecm_rough(n, out, 1);
        else factor_add(out, n, 1);
        return;
    }
    SssBase base;
    SssStats stats = {0};
    Word d = sss_cached_base(&base, n);
    if (!d) {
#ifdef PORTFOLIO_ROOTS
        d = sss_root_policy(&base, branch, &stats, relations);
#else
        sss_relations_reset(relations, &base, &stats);
        d = sss_generate(&base, branch % 4, branch < 4 ? 1 : 8, &stats, sss_relation, relations);
#endif
    }
    if (!d) {
        qs_policy_composite(n, out, 1);
        return;
    }
    if (d <= 1 || d >= n || n % d) abort();
    qs_policy_rough(d, out, 1);
    qs_policy_rough(n/d, out, 1);
}

void service(Word n, Factors *out, unsigned method)
{
    if (!n || n >> 104 || method >= sizeof(names)/sizeof(*names)) abort();
    out->count = 0;
    if (method < 2) {
        back_factor(n, out, method);
        return;
    }
    static const unsigned controls[] = {11, 12, 14, 18};
    unsigned backend = method < 6 ? controls[method-2] : 20+method-6;
    batch_factor(&n, out, 1, 0, backend);
}
