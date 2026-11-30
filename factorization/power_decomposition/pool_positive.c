/* Positive control for the worker-replay probe. Dispatch exactly one addition. */
#include <flint/flint.h>
#include <flint/thread_pool.h>
#include <flint/thread_support.h>
#include <stdlib.h>

static void add_one(void *value) { ++*(int *)value; }

int main(void)
{
    flint_set_num_threads(2);
    thread_pool_handle *handle = NULL;
    slong n = flint_request_threads(&handle, 2);
    if (n != 1) return 1;
    int result = 7;
    thread_pool_wake(global_thread_pool, *handle, 0, add_one, &result);
    thread_pool_wait(global_thread_pool, *handle);
    flint_give_back_threads(handle, n);
    flint_cleanup_master();
    return result != 8;
}
