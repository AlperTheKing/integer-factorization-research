/* Diagnostic code lives only in the checked copy of upstream lindep.c. */
#if GMP_LIMB_BITS == 64 && defined(__SIZEOF_INT128__)
static void gmp_y(mpz_ptr out, mpz_srcptr n, const uint32_t *p,
                  const uint32_t *e, uint32_t len) {
    mpz_t z;
    mpz_init(z);
    mpz_set_ui(out, 1);
    for (uint32_t j = 0; j < len; j++) {
        if (e[j] < 2) continue;
        mpz_set_ui(z, p[j]);
        mpz_powm_ui(z, z, e[j]/2, n);
        mpz_mul(out, out, z);
        mpz_mod(out, out, n);
    }
    mpz_clear(z);
}

static unsigned old_count(const uint32_t *p, const uint32_t *e, uint32_t len) {
    unsigned count = 0;
    for (uint32_t j = 0; j < len; j++) {
        uint32_t k = e[j]/2;
        while (k) {
            unsigned long power = p[j];
            k--;
            while (k && power <= ULONG_MAX/p[j]) {
                power *= p[j];
                k--;
            }
            count++;
        }
    }
    return count;
}

static void check_y(mpz_srcptr n, mpz_srcptr actual, const uint32_t *p, const uint32_t *e,
                    uint32_t len, uint32_t kx, uint32_t ky) {
    mpz_t expected;
    mpz_init(expected);
    gmp_y(expected,n,p,e,len);
    if (mpz_cmp(expected,actual)) abort();
    uint64_t words[128];
    const uint32_t used = tifa_pack_half_exponents(p,e,len,words,128);
    const uint32_t prior = old_count(p,e,len);
    const uint32_t now = used == UINT32_MAX ? prior : (PACKED_PAIR_WORDS ? (used+1)/2 : used);
    if (now != ky) abort();
    gmp_fprintf(stderr,"PX\t%Zx\t%u\t%u\t%u\t%u\t%u\n",n,len,kx,prior,ky,used);
    mpz_clear(expected);
}

int test_packed(void) {
    const uint32_t primes[] = {2,3,5,7,31,61,251,65521,2147483647U,4294967291U};
    uint32_t exps[10];
    uint64_t calls = 0, capacity = 0, largest = 0;
    mpz_t n, expected, actual, a, b, r, t;
    mpz_inits(n,expected,actual,a,b,r,t,NULL);
    for (unsigned bits = 2; bits <= 140; bits++) {
        mpz_set_ui(n,1);
        mpz_mul_2exp(n,n,bits);
        mpz_sub_ui(n,n,1);
        mont2_t m;
        if (mont2_init(&m,n) != (bits <= 128)) return 1;
        if (bits > 128) continue;
        for (unsigned pattern = 0; pattern < 32; pattern++) {
            for (unsigned j = 0; j < 10; j++)
                exps[j] = pattern <= 1 ? pattern : (pattern*29U+j*97U+bits)%73;
            if (pattern == 31) exps[0] = 17000;
            uint64_t y[2] = {1,0};
            uint32_t ky = 999;
            bool ok = packed_y(y,&ky,&m,primes,exps,10);
            if (!ok) {
                if (ky != 999 || y[0] != 1 || y[1] != 0 || pattern != 31) return 2;
                capacity++;
                continue;
            }
            mont2_unscale(y,ky,&m);
            mpz_set_mont2(actual,y);
            gmp_y(expected,n,primes,exps,10);
            if (mpz_cmp(actual,expected)) return 3;
            calls++;
        }
        /* Check the largest admissible second operand, including b much larger than n. */
        mpz_sub_ui(a,n,1);
        uint64_t av[2] = {mpz_getlimbn(a,0),mpz_getlimbn(a,1)};
        uint64_t bv[2] = {UINT64_MAX,UINT64_MAX}, v[2];
        mont2_mul(v,av,bv,&m);
        mpz_set_mont2(actual,v);
        if (mpz_cmp(actual,n) >= 0) return 4;
        mpz_set_ui(r,1);
        mpz_mul_2exp(r,r,128);
        mpz_sub_ui(b,r,1);
        mpz_mul(expected,a,b);
        mpz_mul(t,actual,r);
        mpz_sub(t,t,expected);
        if (!mpz_divisible_p(t,n)) return 5;
        largest++;
    }
    mpz_set_ui(n,100);
    mont2_t m;
    if (mont2_init(&m,n)) return 6;
    mpz_clears(n,expected,actual,a,b,r,t,NULL);
    printf("GMP products %lu, untouched over-capacity fallbacks %lu, maximum operands %lu\n",
           (unsigned long)calls,(unsigned long)capacity,(unsigned long)largest);
    return 0;
}
#else
int test_packed(void) { return 77; }
#endif
