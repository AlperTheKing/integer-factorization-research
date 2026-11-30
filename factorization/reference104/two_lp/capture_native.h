/* Trace-only single-worker build; input and factorization remain native. */
static void capture_poly_start(siqs_ctx_t *ctx, const siqs_poly_t *poly) {
    if (ctx->params.bits < 144 || ctx->params.bits > 192) return;
    if (!ctx->capture_file) {
        const char *path = getenv("TWO_LP_CAPTURE_FILE");
        if (!path || !(ctx->capture_file = fopen(path,"w"))) abort();
        setvbuf(ctx->capture_file,NULL,_IOFBF,1024*1024);
        gmp_fprintf(ctx->capture_file,"F %Zx %ld %u %llu %llu %u %u",ctx->n,ctx->multiplier,
                    ctx->largest_fb_prime,(unsigned long long)ctx->params.large_prime_bound,
                    (unsigned long long)ctx->params.smooth_bound,ctx->params.max_large_primes,ctx->sieve_length);
        for (uint32_t i=0; i<ctx->params.fb_size; ++i) fprintf(ctx->capture_file," %u",ctx->fb[i].p);
        fputc('\n',ctx->capture_file);
    }
    ++ctx->capture_poly;
    gmp_fprintf(ctx->capture_file,"P %llu %u %Zx %Zx %Zx\n",(unsigned long long)ctx->capture_poly,
                poly->b_index,poly->A,poly->DA,poly->B);
}

static void capture_row(siqs_ctx_t *ctx,int32_t x,mpz_srcptr y,mpz_srcptr rest,
                        const siqs_factor_t *factors,uint32_t count,int out,uint64_t a,uint64_t b) {
    if (!ctx->capture_file) return;
    ++ctx->capture_seq;
    gmp_fprintf(ctx->capture_file,"R %llu %d %Zx ",(unsigned long long)ctx->capture_seq,x,y);
    if (rest) gmp_fprintf(ctx->capture_file,"%Zx",rest); else fputc('0',ctx->capture_file);
    fprintf(ctx->capture_file," %d %llu %llu",out,(unsigned long long)a,(unsigned long long)b);
    for (uint32_t i=0;i<count;i++) {
        uint32_t row=factors[i].row;
        if (row) fprintf(ctx->capture_file," %u^%u",ctx->fb[row-1].p,factors[i].exponent);
        else fprintf(ctx->capture_file," -1^%u",factors[i].exponent);
    }
    fputc('\n',ctx->capture_file);
}

static int capture_resolve(siqs_ctx_t *ctx,mpz_srcptr rest,uint64_t *a,uint64_t *b,
                           int32_t x,mpz_srcptr y,const siqs_factor_t *factors,uint32_t count) {
    siqs_cofactor_outcome_t result=siqs_resolve_cofactor_outcome(ctx,rest,a,b);
    int accepted=result==SIQS_COFACTOR_RESOLVED;
    capture_row(ctx,x,y,rest,factors,count,result,accepted?*a:0,accepted?*b:0);
    return accepted;
}
