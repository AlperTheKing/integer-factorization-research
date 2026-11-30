/* macOS-only replay diagnostic. Count a FLINT worker dispatch at its pthread
 * notification, so internal direct calls to thread_pool_wake remain visible. */
#define _DARWIN_C_SOURCE
#include <dlfcn.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>
#include <string.h>

static _Atomic unsigned long dispatched, total, unknown;
static int observe_signal(pthread_cond_t *cond)
{
    Dl_info location = {0};
    atomic_fetch_add(&total, 1);
    if (dladdr(__builtin_return_address(0), &location) && location.dli_sname) {
        if (!strcmp(location.dli_sname, "thread_pool_wake"))
            atomic_fetch_add(&dispatched, 1);
    } else atomic_fetch_add(&unknown, 1);
    return pthread_cond_signal(cond);
}

__attribute__((used, section("__DATA,__interpose")))
static struct { int (*replacement)(pthread_cond_t*); int (*original)(pthread_cond_t*); }
    binding = {observe_signal, pthread_cond_signal};

__attribute__((destructor))
static void report(void)
{
    fprintf(stderr, "pool-probe\t%lu\t%lu\t%lu\n",
            atomic_load(&dispatched), atomic_load(&total), atomic_load(&unknown));
}
