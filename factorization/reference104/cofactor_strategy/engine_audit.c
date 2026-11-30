/* Test-only interposer. The CALL_LOG records actual inputs and verdicts.
 * In normal audit runs the predicate forwards to the real pinned A4 DSO. */
#include <dlfcn.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int a4pair_verdict(uint64_t hi, uint64_t lo) {
    static int (*real_a4)(uint64_t, uint64_t);
    if (!real_a4) {
        void *module = dlopen(getenv("REAL_A4PAIR_LIB"), RTLD_NOW | RTLD_LOCAL);
        if (!module || !(real_a4 = dlsym(module, "a4pair_verdict"))) abort();
    }
    int verdict = real_a4(hi, lo);
    if (getenv("INJECT_A4_ERROR")) verdict = -1;
    FILE *log = fopen(getenv("CALL_LOG"), "a");
    if (!log) abort();
    fprintf(log, "%016" PRIx64 "%016" PRIx64 " %d\n", hi, lo, verdict);
    if (fclose(log)) abort();
    return verdict;
}

/* Supply a controlled divisor so the production Rust path sees a complete
 * but invalid pair, or a native API error even though sieve could finish. */
int cross_probe(const char *stage, const char *n_hex, char *out) {
    (void)stage;
    (void)n_hex;
    const char *injected = getenv("INJECT_DIVISOR");
    if (!injected || strlen(injected) > 32) return -1;
    strcpy(out, injected);
    return 1;
}
