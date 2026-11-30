/* Optional scalar search providers. The loader owns each handle until exit.
 * Only the providers named in the selected schedule are initialized. */
#include <dlfcn.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

static void *(*open_context)(uint64_t, uint64_t);
static int (*apply_stage)(void *, const char *, uint64_t *, uint64_t *);
static void (*close_context)(void *);
static int (*cross_search)(const char *, const char *, char *);

static void *library(const char *path) {
    void *handle = dlopen(path, RTLD_NOW | RTLD_LOCAL);
    if (!handle) {
        fprintf(stderr, "Cannot load %s: %s\n", path, dlerror());
        exit(2);
    }
    return handle;
}

static void *symbol(void *handle, const char *name) {
    void *pointer = dlsym(handle, name);
    if (!pointer) {
        fprintf(stderr, "Missing %s: %s\n", name, dlerror());
        exit(2);
    }
    return pointer;
}

void engine_facul_init(const char *path) {
    void *handle = library(path);
    int (*prepare)(void) = symbol(handle, "facul_prepare");
    open_context = symbol(handle, "facul_open");
    apply_stage = symbol(handle, "facul_apply");
    close_context = symbol(handle, "facul_close");
    if (prepare() < 0) {
        fprintf(stderr, "CADO plan initialization failed\n");
        exit(2);
    }
}

void engine_cross_init(const char *path) {
    cross_search = symbol(library(path), "cross_probe");
}

void *engine_facul_open(uint64_t hi, uint64_t lo) {
    return open_context(hi, lo);
}

int engine_facul_apply(void *ctx, const char *stage, uint64_t *hi, uint64_t *lo) {
    return apply_stage(ctx, stage, hi, lo);
}

void engine_facul_close(void *ctx) {
    close_context(ctx);
}

int engine_cross(const char *stage, const char *n, char *factor) {
    return cross_search(stage, n, factor);
}
