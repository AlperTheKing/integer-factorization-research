/* Common ready-resident residual representation matches the blind method. */
int peel_native(const uint64_t *rest,size_t n,uint64_t bits,uint64_t P,uint64_t L,uint64_t R,
                uint64_t *lp1,uint64_t *lp2,uint8_t *kind,uint64_t *stats) {
    if (!rest || !lp1 || !lp2 || !kind || !stats || !P || P>UINT32_MAX ||
        L>UINT64_MAX/P || P*L!=R) return 0;
    siqs_ctx_t ctx={0};
    ctx.params.bits=(uint32_t)bits;
    ctx.largest_fb_prime=(uint32_t)P;
    ctx.params.max_large_primes=2;
    ctx.params.large_prime_bound=L;
    ctx.params.smooth_bound=R;
    mpz_t tmp;
    mpz_init2(tmp,64);
    uint64_t accepted=0;
    for (size_t i=0;i<n;i++) {
        lp1[i]=0; lp2[i]=0; kind[i]=0;
        if (!rest[i]) continue;
        uint64_t a,b;
        mpz_set_ui(tmp,rest[i]);
        if (siqs_resolve_cofactor_outcome(&ctx,tmp,&a,&b) == SIQS_COFACTOR_RESOLVED) {
            kind[i]=1; lp1[i]=a; lp2[i]=b; accepted++;
        }
    }
    mpz_clear(tmp);
    stats[0]=accepted;
    stats[1]=ctx.split_attempts;
    stats[2]=ctx.split_square;
    stats[3]=ctx.split_ecm;
    stats[4]=ctx.split_siqs;
    stats[5]=ctx.split_rejected;
    stats[6]=ctx.split_fail;
    return 1;
}
