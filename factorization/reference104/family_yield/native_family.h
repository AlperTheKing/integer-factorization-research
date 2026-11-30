/* Diagnostic-only capture; both serial and two-worker coordinators call this chooser. */
static int native_family_choose(siqs_ctx_t *ctx, siqs_poly_t *poly)
{
    int ok = siqs_choose_A(ctx, poly);
    if (!ok) { fprintf(stderr, "NATIVE_MISS %u\n", poly->q_count); return 0; }
    mpz_t product,temp;
    mpz_inits(product,temp,NULL);
    mpz_set_ui(product,1);
    flockfile(stderr);
    gmp_fprintf(stderr,"NATIVE_FAMILY %ld %u %u %u %u %u %u %lu %lu %u %u %u %Zx %Zx",
        ctx->multiplier,ctx->params.poly_d,ctx->params.fb_size,ctx->params.half_interval,
        ctx->largest_fb_prime,poly->q_count,poly->b_limit,
        (unsigned long)ctx->params.large_prime_bound,(unsigned long)ctx->params.smooth_bound,
        poly->A_search->size,poly->A_search->center,poly->A_search->radius,poly->target_A,poly->A);
    for (unsigned j=0;j<poly->q_count;j++) {
        unsigned i=poly->a_index[j], p=ctx->fb[i].p;
        if ((j && i<=poly->a_index[j-1]) || !ctx->fb[i].sqrt_kn || !ctx->fb_in_a[i])
            croak("ordered eligible prime check failed");
        mpz_mul_ui(product,product,p);
        fprintf(stderr," %u",p);
    }
    fputc('\n',stderr);
    funlockfile(stderr);
    if (mpz_cmp(product,poly->A)) croak("A factorization mismatch");
    mpz_mul_ui(temp,product,2U);
    if (mpz_cmp(temp,poly->target_A)<0) croak("A below certified range");
    mpz_mul_ui(temp,poly->target_A,2U);
    if (mpz_cmp(product,temp)>0) croak("A above certified range");
    mpz_clears(product,temp,NULL);
    return 1;
}
#define siqs_choose_A native_family_choose

static void native_check_root(const siqs_ctx_t *ctx,const siqs_poly_t *poly,unsigned i)
{
    const unsigned p=ctx->fb[i].p, off=ctx->params.half_interval % p;
    const uint64_t a=mpz_fdiv_ui(poly->DA,p),b=mpz_fdiv_ui(poly->B,p),c=mpz_fdiv_ui(poly->C,p);
    unsigned roots[2]={ctx->root1[i],ctx->root2[i]};
    int distinct=(i==0) ? ctx->params.poly_d==2 : (!ctx->fb_in_a[i] && ctx->fb[i].sqrt_kn!=0);
    if ((roots[0]!=roots[1])!=distinct || roots[0]>roots[1])
        croak("invalid number/order of polynomial roots");
    for(unsigned j=0;j<2;j++) {
        unsigned r=roots[j];
        if(r>=p) croak("invalid polynomial root index");
        unsigned x=(r+p-off)%p;
        if (((((a*x+2*b)%p)*x+c)%p)!=0) croak("polynomial root mismatch");
    }
}

static void native_check_polynomial(const siqs_ctx_t *ctx,const siqs_poly_t *poly)
{
    unsigned d=ctx->params.poly_d, q=poly->q_count;
    mpz_t r,t;
    mpz_inits(r,t,NULL);
    mpz_mul(r,poly->B,poly->B);
    mpz_sub(r,r,ctx->kn);
    mpz_mul(t,poly->C,poly->DA);
    if(mpz_cmp(r,t) || (d==2 && (!mpz_divisible_2exp_p(poly->C,2) || mpz_even_p(poly->B))))
        croak("SIQS polynomial identity mismatch");
    mpz_abs(r,poly->B);
    mpz_mul_ui(r,r,2);
    mpz_mul_ui(t,poly->A,q+2*(d-1));
    if(mpz_cmp(r,t)>0) croak("B exceeds coefficient bound");
    for(unsigned j=0;j<q;j++) native_check_root(ctx,poly,poly->a_index[j]);
    for(unsigned j=0;j<=16;j++) native_check_root(ctx,poly,j*(ctx->params.fb_size-1)/16);
    mpz_mod(r,poly->B,poly->A);
    mpz_sub(t,poly->A,r);
    if(mpz_cmp(r,t)>0) mpz_swap(r,t);
    flockfile(stderr);
    gmp_fprintf(stderr,"NATIVE_POLY %Zx %u %Zx\n",poly->A,poly->b_index,r);
    funlockfile(stderr);
    mpz_clears(r,t,NULL);
}
