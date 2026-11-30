/* Store only retained magnitudes. cache_words fits the candidate's existing padding. */
#ifndef CACHE_MAX_WORDS
#define CACHE_MAX_WORDS 2
#endif
_Static_assert(CACHE_MAX_WORDS >= 0 && CACHE_MAX_WORDS <= 2,"unsupported compact cache");
#define CACHE_INDEX_BITS 24U
#define CACHE_INDEX_MASK UINT32_C(0x00ffffff)

static int8_t cache_save_norm(siqs_ctx_t *ctx, uint32_t index, mpz_srcptr stripped,
                              int sign, int exponents_fit) {
    size_t count=mpz_size(stripped);
    if (!sign || count==0 || count>CACHE_MAX_WORDS || !exponents_fit ||
        ctx->params.fb_size > CACHE_INDEX_MASK + 1U)
        return 0;
    if (index>=ctx->norm_capacity) {
        uint32_t next=ctx->norm_capacity ? siqs_capacity_double(ctx->norm_capacity) : 32;
        if (next<index+1) next=index+1;
        ctx->norm_cache=(cache_norm_t *)siqs_realloc(ctx->norm_cache,
                                  siqs_array_size(next,sizeof(*ctx->norm_cache)));
        ctx->norm_capacity=next;
    }
    const mp_limb_t *from=mpz_limbs_read(stripped);
    ctx->norm_cache[index].limb[0]=from[0];
    if (count==2) ctx->norm_cache[index].limb[1]=from[1];
    return sign<0 ? -(int8_t)count : (int8_t)count;
}

static INLINE void cache_restore_norm(mpz_ptr out,const cache_norm_t *saved,int8_t signed_count) {
    mp_size_t count=signed_count<0 ? -signed_count : signed_count;
    mp_limb_t *to=mpz_limbs_write(out,count);
    to[0]=saved->limb[0];
    if (count==2) to[1]=saved->limb[1];
    mpz_limbs_finish(out,count);
}
