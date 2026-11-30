/* QA-only interposition of each actually selected provider and both A4 calls. */
#include <dlfcn.h>
#include <limits.h>
#include <stdio.h>
#include <gmp.h>
#include <stdlib.h>
#include <string.h>

static void *entry(const char *var, const char *symbol) {
    void *handle = dlopen(getenv(var), RTLD_NOW | RTLD_LOCAL);
    void *fn = handle ? dlsym(handle, symbol) : NULL;
    if (!fn) abort();
    return fn;
}
static void record(const char *who, mpz_srcptr n, unsigned cap, unsigned budget, unsigned stage, int result) {
    FILE *log = fopen(getenv("PROBE_LOG"), "a");
    if (!log) abort();
    gmp_fprintf(log, "%s %Zx %u %u %u %d\n", who, n, cap, budget, stage, result);
    fclose(log);
}
static int fixture(mpz_ptr p, mpz_ptr q) {
    if (mpz_set_str(p, getenv("PROBE_P"), 16) || mpz_set_str(q, getenv("PROBE_Q"), 16)) abort();
    return 1;
}
int parallel_factor(mpz_srcptr n, mpz_ptr p, mpz_ptr q, unsigned cap) {
    const char *action = getenv("PROBE_SOLVE");
    int result;
    if (!strcmp(action, "real")) {
        int (*fn)(mpz_srcptr,mpz_ptr,mpz_ptr,unsigned) = entry(BACKEND, "parallel_factor");
        result = fn(n,p,q,cap);
    } else if (!strcmp(action,"fixture")) result = fixture(p,q);
    else result = atoi(action);
    record(TAG,n,cap,0,0,result);
    return result;
}
int prelude_factor(mpz_srcptr n, mpz_ptr p, mpz_ptr q, unsigned cap, unsigned budget, unsigned *stage) {
    if (!stage) abort();
    const char *action = getenv("PROBE_PRELUDE");
    int result;
    if (!strcmp(action, "real")) {
        int (*fn)(mpz_srcptr,mpz_ptr,mpz_ptr,unsigned,unsigned,unsigned *) = entry(BACKEND,"prelude_factor");
        result = fn(n,p,q,cap,budget,stage);
    } else if (!strcmp(action,"fixture")) { result = fixture(p,q); *stage=1; }
    else {
        /* Poison both output slots on a miss to test that fallback starts clean. */
        mpz_set_ui(p,3); mpz_set_ui(q,9); *stage=0; result = atoi(action);
    }
    record(TAG,n,cap,budget,*stage,result);
    return result;
}
int a4pair_mpz(mpz_srcptr n) {
    int (*fn)(mpz_srcptr) = entry("ACTUAL_A4", "a4pair_mpz");
    int result = fn(n);
    record("A4",n,0,0,0,result);
    return result;
}
