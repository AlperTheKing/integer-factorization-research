/* Source of reduced_original is the pinned parallel_ref.c with that exported
 * name replaced at build time. This preserves the original factoring entry. */
extern int reduced_original(const mpz_t n, mpz_t p, mpz_t q, unsigned cap);

int reduced_factor(const mpz_t n, mpz_t p, mpz_t q, unsigned cap, unsigned mode) {
    if (mode>REDUCED_TWO_HALF_K2 || cap<1 || cap>2) return 0;
    const unsigned saved = reduced_active;
    reduced_active = mode;
    int outcome = reduced_original(n,p,q,cap);
    reduced_active = saved;
    return outcome;
}

/* No sieve and no candidate factors requested. Set up just the actual selected
 * signed discriminant, native factor base, and residual/candidate bounds. */
int reduced_setup(const char *hex, unsigned mode, int64_t *integer, double *real) {
    if (!hex || !integer || !real || mode>REDUCED_TWO_HALF_K2) return 0;
    mpz_t n;
    mpz_init(n);
    if (mpz_set_str(n,hex,16) || mpz_sgn(n)<=0 || mpz_even_p(n) ||
        mpz_sizeinbase(n,2)<144 || mpz_sizeinbase(n,2)>192) {
        mpz_clear(n);
        return 0;
    }
    const unsigned saved = reduced_active;
    reduced_active=mode;
    siqs_ctx_t ctx;
    siqs_factor_array_t factors;
    siqs_factor_array_init(&factors,n);
    siqs_ctx_init(&ctx,n,n,&factors,NULL,0);
    int ok=siqs_build_factor_base(&ctx);
    if (ok) {
        siqs_set_large_prime_bounds(&ctx);
        const siqs_parameters_t *p=&ctx.params;
        integer[0]=ctx.multiplier; integer[1]=p->fb_size;
        integer[2]=p->q_count; integer[3]=p->half_interval;
        integer[4]=ctx.largest_fb_prime; integer[5]=(int64_t)p->large_prime_bound;
        integer[6]=(int64_t)p->smooth_bound; integer[7]=p->max_large_primes;
        integer[8]=p->target_relations; integer[9]=p->relation_extra;
        integer[10]=siqs_bids_enabled(&ctx); integer[11]=p->poly_d;
        real[0]=p->lp_multiplier; real[1]=p->sieve_hit_bound_nominal;
        real[2]=p->sieve_hit_bound;
    }
    siqs_ctx_clear(&ctx);
    gmp_siqs_free(factors.values,factors.count);
    free(factors.primality);
    reduced_active=saved;
    mpz_clear(n);
    return ok;
}
