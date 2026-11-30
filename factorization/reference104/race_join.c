/* Bridge a scoped two-worker sieve to a Rust-owned worker. Retain the
 * primary service's input/output checks, TIFA option setup and cleanup. */
#include <stdlib.h>
#include "race_native.c"

typedef void *(*native_worker)(void *);
typedef void (*submit_worker)(void *, native_worker, void *);
typedef int (*finish_worker)(void *);

typedef struct {
    submit_worker submit;
    finish_worker finish;
    void *context;
    uint64_t *stats;
} join_binding;

/* Only the owner submits and joins. Its helper receives the per-round
 * counters through SIQS's explicit shared context, independently of TLS. */
static _Thread_local join_binding *current_join;

uint64_t *join_active_stats(void) {
    return current_join ? current_join->stats : NULL;
}

void join_submit_worker(native_worker run, void *argument) {
    ++current_join->stats[1];
    current_join->submit(current_join->context, run, argument);
}

void join_finish_worker(void) {
    const int completed = current_join->finish(current_join->context);
    if (completed == 1) {
        ++current_join->stats[2];
    } else if (completed == 0) {
        ++current_join->stats[3];
    } else {
        abort();
    }
}

/* finish must return only after the worker is quiescent or its offer is
 * withdrawn without invocation; 'argument' belongs to this solver call. */
int race_join_native(const char *hex, char *out, stop_function stop,
                     submit_worker submit, finish_worker finish,
                     void *context, uint64_t *stats) {
    if (!submit || !finish || !stats || current_join) return -1;
    memset(stats, 0, 8 * sizeof(*stats));
    join_binding binding = {submit, finish, context, stats};
    current_join = &binding;
    const int result = complete(hex, out, TIFA_FACTOR_BALANCED, 2, stop, context);
    current_join = NULL;
    return result;
}
