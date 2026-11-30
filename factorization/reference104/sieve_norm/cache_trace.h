/* Diagnostic-only GMP reconstruction, also used to compare ordered traces. */
static void cache_audit(siqs_ctx_t *ctx,const siqs_poly_t *poly,int x,mpz_srcptr y,
                        mpz_srcptr rest,const siqs_factor_t *factors,uint32_t count,
                        int8_t cached,uint32_t omitted) {
    mpz_t exact,product,power;
    mpz_inits(exact,product,power,NULL);
    mpz_mul(exact,y,y);mpz_sub(exact,exact,ctx->kn);mpz_set(product,rest);
    for (uint32_t i=0;i<count;i++) {
        uint32_t row=factors[i].row,e=factors[i].exponent;
        if (row==0) { if (e&1) mpz_neg(product,product); }
        else { mpz_ui_pow_ui(power,ctx->fb[row-1].p,e);mpz_mul(product,product,power); }
    }
    if (mpz_cmp(exact,product)!=0) croak("SIQS: independent candidate reconstruction failed");
    flockfile(stderr);
    gmp_fprintf(stderr,"NORM %Zx %Zx %Zx %d %Zx %Zx %d %u",ctx->n,poly->DA,poly->B,x,y,rest,cached,omitted);
    for (uint32_t i=0;i<count;i++) fprintf(stderr," %u^%u",factors[i].row,factors[i].exponent);
    fputc('\n',stderr);funlockfile(stderr);
    mpz_clears(exact,product,power,NULL);
}
