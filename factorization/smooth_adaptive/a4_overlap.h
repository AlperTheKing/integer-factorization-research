/* Additional entry points for a helper that checks all small factors while
 * the caller owns the residual, its fallback and its large descendants. */
static int a4_overlap_begin(struct a4_shards *s,const uint32_t *exponents)
{
    s->len=0;
    for (unsigned i=0;i<BASE;i++) if (exponents[i]) {
        if (exponents[i]>MAX_BITS) return -1;
        s->ids[s->len++]=(unsigned char)i;
    }
    if (s->len<24) return 0;
    s->caller_calls=s->helper_calls=0;
    s->split=2;
    pthread_mutex_lock(&s->lock);
    s->pending=1;
    pthread_cond_signal(&s->signal);
    pthread_mutex_unlock(&s->lock);
    return 1;
}

static int a4_overlap_join(struct a4_shards *s)
{
    pthread_mutex_lock(&s->lock);
    while (s->pending) pthread_cond_wait(&s->signal,&s->lock);
    int ok=s->helper_ok;
    pthread_mutex_unlock(&s->lock);
    return ok;
}

static uint64_t a4_intersection(uint64_t a,uint64_t b,uint64_t c,uint64_t d)
{
    uint64_t start=a>c ? a : c, end=b<d ? b : d;
    return end>start ? end-start : 0;
}
