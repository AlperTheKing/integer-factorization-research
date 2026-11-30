/* Compiled in the pinned ecm_schedule.c TU to share its immutable native levels,
 * exact budget comparison and precomputed mont_ecm_nth_curve plans. */
#define LEVEL_EXPORT __attribute__((visibility("default")))
#define LEVELS_IN_STUDY 9U
static pthread_once_t level_once = PTHREAD_ONCE_INIT;
static ecm_schedule_t *level_plans;
static void level_prepare(void) { level_plans=alloc_ecm_schedule(60); }

LEVEL_EXPORT unsigned level_count(mpz_srcptr n) {
    if (!n || mpz_sgn(n)<=0 || mpz_even_p(n) ||
        mpz_sizeinbase(n,2)<132 || mpz_sizeinbase(n,2)>192) return 0;
    ecm_schedule_t shape={0};
    shape.nlevels=LEVELS_IN_STUDY;
    level_iter_t it;
    init_level_iter(&it,n,0,60,0.2,true,false);
    unsigned id,count=0;
    while (next_level(&it,&shape,&id)) count++;
    return count;
}

LEVEL_EXPORT int level_info(unsigned id,unsigned *b1,unsigned *first,unsigned *curves) {
    if (id>=LEVELS_IN_STUDY || !b1 || !first || !curves) return 0;
    *b1=levels[id].b1;
    *curves=levels[id].ncurves;
    *first=0;
    for (unsigned i=0;i<id;i++) *first+=levels[i].ncurves;
    return 1;
}

typedef struct {
    mpz_srcptr n;
    const mont_ecm_plan_t *plan;
    pthread_mutex_t mutex;
    pthread_cond_t ready,done;
    bool work,stop;
    unsigned next,best;
    mpz_t factor;
} level_pool;

/* IDs are claimed in order. Once a hit is known, any already-issued smaller
 * ID still completes and can replace it. Therefore both caps return the same
 * first successful global curve ID irrespective of completion order. */
static void level_work(level_pool *pool) {
    mpz_t factor;
    mpz_init(factor);
    for (;;) {
        pthread_mutex_lock(&pool->mutex);
        if (pool->next>=pool->best) {
            pthread_mutex_unlock(&pool->mutex);
            break;
        }
        unsigned id=pool->next++;
        pthread_mutex_unlock(&pool->mutex);
        if (mont_ecm_nth_curve(factor,pool->n,id,pool->plan)) {
            pthread_mutex_lock(&pool->mutex);
            if (id<pool->best) {
                pool->best=id;
                mpz_set(pool->factor,factor);
            }
            pthread_mutex_unlock(&pool->mutex);
        }
    }
    mpz_clear(factor);
}

static void *level_worker(void *data) {
    level_pool *pool=data;
    pthread_mutex_lock(&pool->mutex);
    for (;;) {
        while (!pool->work && !pool->stop) pthread_cond_wait(&pool->ready,&pool->mutex);
        if (pool->stop) break;
        pthread_mutex_unlock(&pool->mutex);
        level_work(pool);
        pthread_mutex_lock(&pool->mutex);
        pool->work=false;
        pthread_cond_signal(&pool->done);
    }
    pthread_mutex_unlock(&pool->mutex);
    return NULL;
}

static int level_serial(mpz_ptr factor,mpz_srcptr n,const unsigned *order,unsigned count,
                        unsigned *hit) {
    for (unsigned i=0;i<count;i++) {
        unsigned id=order[i],b1,first,curves;
        level_info(id,&b1,&first,&curves);
        const mont_ecm_plan_t *plan=acquire_plan(level_plans,id);
        if (!plan) return -1;
        for (unsigned k=first;k<first+curves;k++) {
            if (mont_ecm_nth_curve(factor,n,k,plan)) {
                release_plan(level_plans,id);
                *hit=k+1;
                return 1;
            }
        }
        release_plan(level_plans,id);
    }
    return 0;
}

static int level_parallel(mpz_ptr factor,mpz_srcptr n,const unsigned *order,unsigned count,
                          unsigned *hit) {
    level_pool pool={.n=n,.mutex=PTHREAD_MUTEX_INITIALIZER,
                     .ready=PTHREAD_COND_INITIALIZER,.done=PTHREAD_COND_INITIALIZER};
    pthread_t worker;
    int result=0;
    mpz_init(pool.factor);
    int started=pthread_create(&worker,NULL,level_worker,&pool)==0;
    if (!started) result=-1;
    for (unsigned i=0;started && i<count && !result;i++) {
        unsigned id=order[i],b1,first,curves;
        level_info(id,&b1,&first,&curves);
        const mont_ecm_plan_t *plan=acquire_plan(level_plans,id);
        if (!plan) { result=-1; break; }
        pthread_mutex_lock(&pool.mutex);
        pool.plan=plan;
        pool.next=first;
        pool.best=first+curves;
        pool.work=true;
        pthread_cond_signal(&pool.ready);
        pthread_mutex_unlock(&pool.mutex);
        level_work(&pool);
        pthread_mutex_lock(&pool.mutex);
        while (pool.work) pthread_cond_wait(&pool.done,&pool.mutex);
        if (pool.best<first+curves) {
            mpz_set(factor,pool.factor);
            *hit=pool.best+1;
            result=1;
        }
        pthread_mutex_unlock(&pool.mutex);
        release_plan(level_plans,id);
    }
    if (started) {
        pthread_mutex_lock(&pool.mutex);
        pool.stop=true;
        pthread_cond_signal(&pool.ready);
        pthread_mutex_unlock(&pool.mutex);
        pthread_join(worker,NULL);
    }
    pthread_cond_destroy(&pool.done);
    pthread_cond_destroy(&pool.ready);
    pthread_mutex_destroy(&pool.mutex);
    mpz_clear(pool.factor);
    return result;
}

LEVEL_EXPORT int level_schedule(mpz_srcptr n,mpz_ptr p,mpz_ptr q,unsigned cap,
                                const unsigned *order,unsigned count,unsigned *stage) {
    if (stage) *stage=0;
    if (!n || !p || !q || p==q || p==n || q==n || (cap!=1 && cap!=2)) return -1;
    mpz_set_ui(p,0);
    mpz_set_ui(q,0);
    unsigned maximum=level_count(n);
    if (!maximum || count>maximum || (count && !order)) return -1;
    unsigned seen=0;
    for (unsigned i=0;i<count;i++) {
        if (order[i]>=maximum || (seen & (1U<<order[i]))) return -1;
        seen|=1U<<order[i];
    }
    if (!count) return 0;
    pthread_once(&level_once,level_prepare);
    unsigned hit=0;
    int status=cap==1 ? level_serial(p,n,order,count,&hit)
                      : level_parallel(p,n,order,count,&hit);
    if (status==1) {
        if (mpz_cmp_ui(p,1)<=0 || mpz_cmp(p,n)>=0 || !mpz_divisible_p(n,p)) status=-1;
        else {
            mpz_divexact(q,n,p);
            if (mpz_cmp(p,q)>0) mpz_swap(p,q);
            if (stage) *stage=hit;
        }
    }
    if (status!=1) { mpz_set_ui(p,0); mpz_set_ui(q,0); }
    return status;
}

LEVEL_EXPORT int level_factor(mpz_srcptr n,mpz_ptr p,mpz_ptr q,unsigned cap,
                              unsigned id,unsigned *stage) {
    return level_schedule(n,p,q,cap,&id,1,stage);
}
