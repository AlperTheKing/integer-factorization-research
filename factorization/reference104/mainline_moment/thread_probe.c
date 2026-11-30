/* Diagnostic-only pthread and sieve instrumentation; separately linked into each test DSO. */
#include <errno.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>

struct args { void *(*fn)(void *); void *arg; };
static _Atomic unsigned create_calls, created, joined, live, peak_live, active, peak_active;
static _Atomic unsigned main_polys, child_polys, positive, negative;
static pthread_t caller;

static void max_seen(_Atomic unsigned *peak, unsigned value) {
    unsigned prior=atomic_load(peak);
    while (prior<value && !atomic_compare_exchange_weak(peak,&prior,value)) { }
}

void thread_probe_start(void) {
    caller=pthread_self();
    create_calls=created=joined=live=peak_live=active=peak_active=0;
    main_polys=child_polys=positive=negative=0;
}
static void *entry(void *data) {
    struct args job=*(struct args *)data;
    free(data);
    max_seen(&peak_live,atomic_fetch_add(&live,1)+1);
    void *r=job.fn(job.arg);
    atomic_fetch_sub(&live,1);
    return r;
}
int thread_probe_create(pthread_t *thread,const pthread_attr_t *attr,void *(*fn)(void *),void *arg) {
    atomic_fetch_add(&create_calls,1);
    if (getenv("MSIQS_CHECK_CREATE_FAILURE")) return EAGAIN;
    struct args *job=malloc(sizeof(*job));
    if (!job) return ENOMEM;
    job->fn=fn;job->arg=arg;
    int error=pthread_create(thread,attr,entry,job);
    if(error) free(job);
    else atomic_fetch_add(&created,1);
    return error;
}
int thread_probe_join(pthread_t thread,void **ret) {
    int error=pthread_join(thread,ret);
    if(!error) atomic_fetch_add(&joined,1);
    return error;
}
void thread_probe_poly(int sign) {
    if(pthread_equal(caller,pthread_self())) atomic_fetch_add(&main_polys,1);
    else atomic_fetch_add(&child_polys,1);
    if(sign<0) atomic_fetch_add(&negative,1); else atomic_fetch_add(&positive,1);
    max_seen(&peak_active,atomic_fetch_add(&active,1)+1);
}
void thread_probe_poly_done(void) { atomic_fetch_sub(&active,1); }
void thread_probe_report(void) {
    fprintf(stderr,"THREAD %u %u %u %u %u %u %u %u %u %u %u\n",
            (unsigned)create_calls,(unsigned)created,(unsigned)joined,
            1+(unsigned)peak_live,(unsigned)peak_active,(unsigned)main_polys,(unsigned)child_polys,
            (unsigned)positive,(unsigned)negative,(unsigned)live,(unsigned)active);
}
