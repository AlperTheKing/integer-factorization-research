/* The prior provider header owns partition/product validation, recursion and DSO-local free. */
#ifdef CROSS_NO_SPLIT_TEST
#define upstream_siqs cross_test_siqs
#define upstream_siqs_free cross_test_free
#define q9_siqs cross_test_siqs
#define q9_siqs_free cross_test_free
#endif
#include "provider_leaf.h"

static bool cross_external;
void cross_setup(void) {
    const char *pre=getenv("EARLY_FACTOR_MODE");
    const char *terminal=getenv("EARLY_TERMINAL");
    if (pre && strcmp(pre,"stock") && strcmp(pre,"ecm")) {
        fputs("The crossed driver accepts stock or ecm for EARLY_FACTOR_MODE\n",stderr); exit(2);
    }
    if (terminal && strcmp(terminal,"paired") && strcmp(terminal,"q9")) {
        fputs("EARLY_TERMINAL accepts paired or q9\n",stderr); exit(2);
    }
    cross_external=terminal && !strcmp(terminal,"q9");
    q9_enabled=1;
    main_workers=1;
}

static bool cross_finish(mpz_array_t* f, uint32_array_t* mult, const mpz_t n,
                         factoring_mode_t mode) {
    bool hit=false;
    if (cross_external) hit=external_leaf(f,mult,n,mode);
#ifdef EXTERNAL_LEAF_CHECK
    gmp_fprintf(stderr,"CROSS\t%Zx\t%s\n",n,
                cross_external ? (hit ? "external" : "fallback") : "paired");
#endif
    return hit;
}
