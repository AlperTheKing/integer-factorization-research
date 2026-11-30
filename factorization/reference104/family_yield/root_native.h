/* Included just before siqs_first_B_and_roots, after its native helpers. */
static void *fy_generator_state(const siqs_ctx_t *ctx, siqs_poly_t *poly)
{
    if (poly->fy_init_attempted) return poly->fy_state;
    poly->fy_init_attempted=1;
    size_t n=ctx->params.fb_size;
    uint32_t *roots=malloc(n*sizeof(*roots));
    if (!roots) return NULL;
    for (size_t j=0;j<n;j++) roots[j]=ctx->fb[j].sqrt_kn;
    poly->fy_state=fy_roots_new(ctx->prime,roots,n,FY_CACHE_COLUMNS);
    free(roots);
    return poly->fy_state;
}

static void fy_special(siqs_ctx_t *ctx,siqs_poly_t *poly)
{
    siqs_set_special_roots(ctx,poly);
    siqs_set_special_corrections(ctx,poly);
}

#ifdef FY_DIFFERENTIAL
static void fy_zero_even_padding(siqs_poly_t *poly,size_t n)
{
    for (uint32_t i=0;i+1<poly->q_count;i++) poly->corrections[(size_t)i*n]=0;
}

static void fy_compare(siqs_ctx_t *ctx,siqs_poly_t *poly)
{
    const size_t n=ctx->params.fb_size, c=n*(poly->q_count-1);
    if (!poly->fy_scratch) poly->fy_scratch=siqs_malloc((2*n+c)*sizeof(uint32_t));
    uint32_t *r1=ctx->root1,*r2=ctx->root2,*corr=poly->corrections;
    fy_zero_even_padding(poly,n);
    ctx->root1=poly->fy_scratch;
    ctx->root2=poly->fy_scratch+n;
    poly->corrections=poly->fy_scratch+2*n;
    fy_original_ordinary(ctx,poly);
    fy_special(ctx,poly);
    fy_zero_even_padding(poly,n);
    for(size_t j=0;j<n;j++) {
        if(r1[j]!=ctx->root1[j] || r2[j]!=ctx->root2[j])
            croak("root initializer mismatch at FB index %zu",j);
    }
    for(size_t j=0;j<c;j++) {
        if(corr[j]!=poly->corrections[j])
            croak("root correction mismatch at Gray bit %zu, FB index %zu",j/n,j%n);
    }
    ctx->root1=r1;
    ctx->root2=r2;
    poly->corrections=corr;
}

static void fy_family_log(const siqs_ctx_t *ctx,const siqs_poly_t *poly,
                          unsigned delta,int used,int forced)
{
    size_t n=ctx->params.fb_size, q=poly->q_count;
    const char *status=used ? "verified" : forced ? "forced" : "fallback";
    uint64_t hits=0, misses=0;
    if(poly->fy_state) fy_roots_stats(poly->fy_state,&hits,&misses);
    flockfile(stderr);
    gmp_fprintf(stderr,"ROOT_FAMILY %Zx %p %u %zu %zu %u %u %s %zu %llu %llu",
            poly->A,(void *)poly,ctx->params.bits,n,q,ctx->params.poly_d,delta,status,
            used ? n*(q+1) : 0U,(unsigned long long)hits,(unsigned long long)misses);
    for(size_t j=0;j<q;j++) fprintf(stderr," %u",poly->a_index[j]);
    fputc('\n',stderr);
    funlockfile(stderr);
}
#endif

static void fy_family_setup(siqs_ctx_t *ctx,siqs_poly_t *poly,const uint32_t *gamma,unsigned delta)
{
    int used=0;
    size_t n=ctx->params.fb_size;
    const unsigned q=poly->q_count;
    const int eligible=ctx->params.bits>=198 && ctx->params.bits<=206 && q>=6 && q<=9;
    if(eligible && fy_generator_state(ctx,poly)) {
#ifdef FY_DIFFERENTIAL
        /* Poison ordinary and special cells so identical uninitialized bytes
         * cannot mask an omitted root or correction at any meaningful index. */
        memset(ctx->root1,0xff,n*sizeof(uint32_t));
        memset(ctx->root2,0xff,n*sizeof(uint32_t));
        memset(poly->corrections,0xff,(q-1)*n*sizeof(uint32_t));
#endif
        used=fy_roots_fill(poly->fy_state,ctx->params.poly_d,ctx->params.half_interval,
                poly->a_index,gamma,q,delta,ctx->root1,ctx->root2,poly->corrections);
    }
#ifdef FY_DIFFERENTIAL
    int forced=0;
    if(used && !poly->fy_forced && getenv("FY_FORCE_FIRST_FALLBACK")) {
        /* Simulate return 0 after partially populating the destinations. */
        forced=1;
        poly->fy_forced=1;
        used=0;
        memset(ctx->root1,0xff,n*sizeof(uint32_t));
        memset(ctx->root2,0xff,n*sizeof(uint32_t));
        memset(poly->corrections,0xff,(q-1)*n*sizeof(uint32_t));
    }
#endif
    if(!used) fy_original_ordinary(ctx,poly);
    fy_special(ctx,poly);
#ifdef FY_DIFFERENTIAL
    if(used) fy_compare(ctx,poly);
    if(eligible) fy_family_log(ctx,poly,delta,used,forced);
#endif
}
