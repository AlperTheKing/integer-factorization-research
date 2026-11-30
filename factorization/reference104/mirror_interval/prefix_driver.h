#include <dlfcn.h>
unsigned prefix_target;
int prefix_trace;
uint64_t prefix_start, prefix_before_fills, prefix_after_fills;
uint64_t prefix_now(void) { return nanos(CLOCK_MONOTONIC); }
static int (*prefix_a4)(uint64_t, uint64_t);
static void prefix_load_a4(void) {
    const char *path = getenv("A4PAIR_LIB");
    void *lib = path ? dlopen(path, RTLD_NOW | RTLD_LOCAL) : NULL;
    if (!lib) abort();
    prefix_a4 = (int (*)(uint64_t, uint64_t))dlsym(lib, "a4pair_verdict");
    if (!prefix_a4) abort();
    prefix_trace = getenv("PREFIX_TRACE") != NULL;
}
