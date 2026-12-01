/* The linker exports only the manifest-index API. VO receives a root already
   screened by TIFA. Each square-free fixture is exactly 130 bits, so a strict
   divisor can never enter the root-only branch of either patched unit. */
#include <gmp.h>
#include <stdint.h>
#include "vo_siqs208.h"

#define REF_TIFA 1
#define fixture_init upstream_init
#define fixture_close upstream_close
#define fixture_call upstream_call
#include "../../../multi_leaf/reference/bridge.c"
#undef fixture_init
#undef fixture_close
#undef fixture_call

static vo_ctx208_t *context;
#ifdef JOIN_OBSERVE
/* 0 before prepass, 1 p-1 hit, 2 ECM hit, 3 VO hit, 4 ordinary SIQS fallback. */
static unsigned method, curves;

void join_observe(unsigned event) {
    if (event == 5) ++curves;
    else method = event;
}

int fixture_diagnostic(unsigned *ncurves) {
    *ncurves = curves;
    return (int)method;
}
#endif

int join_vo_divisor(mpz_t g, const mpz_t n) {
    u256 number = {{0}};
    /* Caller is the sole root-only branch and already checked its width. */
    mpz_export(number.w, NULL, -1, sizeof(uint64_t), 0, 0, n);
    const u256 divisor = vo_siqs208_factor(context, number, NULL);
    mpz_import(g, 4, -1, sizeof(uint64_t), 0, 0, divisor.w);
    int ok = mpz_cmp_ui(g, 1) > 0 && mpz_cmp(g, n) < 0 && mpz_divisible_p(n, g);
#ifdef JOIN_OBSERVE
    join_observe(ok ? 3 : 4);
#endif
    return ok;
}

int fixture_init(void) {
    vo_siqs208_global_init();
    context = vo_ctx208_create();
    return context != NULL;
}

void fixture_close(void) {
    if (context) vo_ctx208_destroy(context);
    context = NULL;
}

int fixture_call(unsigned idx, int partial, uint64_t out[4][4]) {
    if (!context || partial || idx >= FIXTURE_COUNT) return 0;
#ifdef JOIN_OBSERVE
    method = 0;
    curves = 0;
#endif
    return upstream_call(idx, 0, out);
}
