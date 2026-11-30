/* Included in the driver following its pinned scalar accepted() definition.
 * The helper is signaled only for independent checks on 2..997. */
#include <pthread.h>

enum a4_policy { A4_SERIAL, A4_GUARD40, A4_ALWAYS };
struct a4_shards {
    pthread_t thread;
    pthread_mutex_t lock;
    pthread_cond_t signal;
    enum a4_policy policy;
    unsigned char ids[BASE];
    unsigned len, caller_calls, helper_calls;
    int pending, stopping, initialized, helper_ok, split, ledger;
    prime_fn decide;
};

static int a4_visit_ids(const struct a4_shards *s, unsigned index, unsigned step, unsigned *calls)
{
    int ok=1;
    for (;index<s->len;index+=step) {
        if (!accepted(s->decide(ps[s->ids[index]]))) ok=0;
        ++*calls;
    }
    return ok;
}

static void *a4_worker(void *arg)
{
    struct a4_shards *s=arg;
    pthread_mutex_lock(&s->lock);
    for (;;) {
        while (!s->pending && !s->stopping) pthread_cond_wait(&s->signal,&s->lock);
        if (s->stopping) break;
        pthread_mutex_unlock(&s->lock);
        unsigned calls=0;
        int ok=a4_visit_ids(s,1,2,&calls);
        pthread_mutex_lock(&s->lock);
        s->helper_ok=ok;
        s->helper_calls=calls;
        s->pending=0;
        pthread_cond_signal(&s->signal);
    }
    pthread_mutex_unlock(&s->lock);
    return NULL;
}

static int a4_shards_init(struct a4_shards *s, prime_fn decide, unsigned workers)
{
    const char *p=getenv("SA_A4_POLICY");
    s->policy=A4_GUARD40;
    if (p) {
        if (!strcmp(p,"serial")) s->policy=A4_SERIAL;
        else if (!strcmp(p,"always")) s->policy=A4_ALWAYS;
        else if (strcmp(p,"guard40")) return 0;
    }
    s->decide=decide;
    s->ledger=getenv("SA_A4_LEDGER")!=NULL;
    if (workers==1 || s->policy==A4_SERIAL) return 1;
    if (pthread_mutex_init(&s->lock,NULL)) return 0;
    if (pthread_cond_init(&s->signal,NULL)) { pthread_mutex_destroy(&s->lock); return 0; }
    if (pthread_create(&s->thread,NULL,a4_worker,s)) {
        pthread_cond_destroy(&s->signal);
        pthread_mutex_destroy(&s->lock);
        return 0;
    }
    s->initialized=1;
    return 1;
}

static void a4_shards_free(struct a4_shards *s)
{
    if (!s->initialized) return;
    pthread_mutex_lock(&s->lock);
    s->stopping=1;
    pthread_cond_signal(&s->signal);
    pthread_mutex_unlock(&s->lock);
    pthread_join(s->thread,NULL);
    pthread_cond_destroy(&s->signal);
    pthread_mutex_destroy(&s->lock);
}

static int a4_small_factors(struct a4_shards *s,const uint32_t *exponents)
{
    s->len=s->caller_calls=s->helper_calls=0;
    s->split=0;
    if (!s->initialized) {
        for (unsigned i=0;i<BASE;i++) if (exponents[i]) {
            if (exponents[i]>MAX_BITS || !accepted(s->decide(ps[i]))) return 0;
            ++s->caller_calls;
        }
        return 1;
    }
    for (unsigned i=0;i<BASE;i++) if (exponents[i]) {
        if (exponents[i]>MAX_BITS) return 0;
        s->ids[s->len++]=(unsigned char)i;
    }
    unsigned minimum=s->policy==A4_ALWAYS ? 2U : 40U;
    if (s->len<minimum) return a4_visit_ids(s,0,1,&s->caller_calls);
    s->split=1;
    pthread_mutex_lock(&s->lock);
    s->pending=1;
    pthread_cond_signal(&s->signal);
    pthread_mutex_unlock(&s->lock);
    int ok=a4_visit_ids(s,0,2,&s->caller_calls);
    pthread_mutex_lock(&s->lock);
    while (s->pending) pthread_cond_wait(&s->signal,&s->lock);
    int helper_ok=s->helper_ok;
    pthread_mutex_unlock(&s->lock);
    return ok && helper_ok;
}
