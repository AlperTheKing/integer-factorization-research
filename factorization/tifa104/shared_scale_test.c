/* Compiled in a test-only copy of the real two-limb native extractor. */
#if GMP_LIMB_BITS == 64 && defined(__SIZEOF_INT128__)
int shared_scale_test(void) {
    static const uint32_t count[][2] = {
        {0,0}, {1,0}, {0,1}, {41,41}, {1,18}, {18,1}, {40,41}, {41,40},
        {UINT32_MAX,UINT32_MAX-1}, {1,UINT32_MAX}, {UINT32_MAX,0}
    };
    mpz_t n, factor, x, y, X, Y, u, v, common, R, t, g, h, scratch;
    mpz_inits(n,factor,x,y,X,Y,u,v,common,R,t,g,h,scratch,NULL);
    mpz_set_ui(R,1);
    mpz_mul_2exp(R,R,128);
    gmp_randstate_t rng;
    gmp_randinit_mt(rng);
    gmp_randseed_ui(rng,62873);
    unsigned long checks = 0, proper = 0;
    for (unsigned bits = 3; bits <= 128; ++bits) {
        mpz_set_ui(factor,1);
        mpz_mul_2exp(factor,factor,bits/2);
        mpz_sub_ui(factor,factor,1);
        mpz_set_ui(n,1);
        mpz_mul_2exp(n,n,bits-bits/2);
        mpz_sub_ui(n,n,1);
        mpz_mul(n,n,factor);
        mont2_t mod;
        if (!mont2_init(&mod,n)) return 1;
        for (unsigned k=0; k<sizeof(count)/sizeof(count[0]); ++k) {
            const uint32_t kx=count[k][0], ky=count[k][1];
            mpz_urandomm(x,rng,n);
            mpz_urandomm(y,rng,n);
            for (unsigned style=0; style<4; ++style) {
                if (style==1) { mpz_neg(x,x); mpz_addmul_ui(x,n,7); }
                if (style==2) { mpz_set_ui(x,0); mpz_set(y,factor); }
                if (style==3) { mpz_set_ui(x,0); mpz_set_ui(y,0); }
                uint64_t rx[2], ry[2];
                mont2_residue(rx,x,n,&mod,scratch);
                mont2_residue(ry,y,n,&mod,scratch);
                mont2_align_scales(rx,kx,ry,ky,&mod);
                mpz_set_mont2(u,rx);
                mpz_set_mont2(v,ry);
                mpz_powm_ui(t,R,kx,n);
                mpz_mul(X,x,t);
                mpz_mod(X,X,n);
                mpz_powm_ui(t,R,ky,n);
                mpz_mul(Y,y,t);
                mpz_mod(Y,Y,n);
                mpz_powm_ui(common,R,kx<ky?kx:ky,n);
                mpz_mul(t,u,common);
                mpz_mod(t,t,n);
                if (mpz_cmp(t,X)) return 2;
                mpz_mul(t,v,common);
                mpz_mod(t,t,n);
                if (mpz_cmp(t,Y)) return 3;
                for (unsigned plus=0; plus<2; ++plus) {
                    if (plus) mpz_add(t,X,Y); else mpz_sub(t,X,Y);
                    mpz_gcd(g,t,n);
                    if (plus) mpz_add(t,u,v); else mpz_sub(t,u,v);
                    mpz_gcd(h,t,n);
                    if (mpz_cmp(g,h)) return 4;
                    proper += mpz_cmp_ui(g,1)>0 && mpz_cmp(g,n)<0;
                    ++checks;
                }
            }
        }
    }
    gmp_randclear(rng);
    mpz_clears(n,factor,x,y,X,Y,u,v,common,R,t,g,h,scratch,NULL);
    printf("%lu gcd comparisons, %lu proper divisors\n",checks,proper);
    return proper ? 0 : 5;
}
#else
int shared_scale_test(void) { return 77; }
#endif
