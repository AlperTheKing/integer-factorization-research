// Included in tifa_factor.c after stock add_found and before its last SIQS call.
extern mpz_t *gmp_siqs(const mpz_t, uint32_t*, uint32_t, int);
extern void gmp_siqs_free(mpz_t*, uint32_t);
extern bool external_leaf_accumulate(mpz_ptr, mpz_srcptr, mpz_srcptr);

enum leaf_event {LE_ATTEMPT, LE_SPLIT, LE_PARTS, LE_DIVISOR_GCD, LE_OVERLAP,
                LE_COMPOSITE, LE_NOSPLIT, LE_BAD, LE_RECURSE_FAILED, LE_STOCK,
                LE_TRIAL_GCD, LE_EVENTS};
#ifdef EXTERNAL_LEAF_CHECK
_Thread_local uint64_t leaf_events[LE_EVENTS];
#define LE_COUNT(event) (++leaf_events[event])
#else
#define LE_COUNT(event) ((void)0)
#endif

static bool leaf_partition(const mpz_t n, mpz_t* parts, uint32_t count) {
    if (parts==NULL || count<2 || count>mpz_sizeinbase(n,2)) return false;
    mpz_t product;
    mpz_init_set_ui(product,1);
    bool valid=true;
    for (uint32_t i=0;valid && i<count;i++)
        valid=external_leaf_accumulate(product,parts[i],n);
    valid=valid && mpz_cmp(product,n)==0;
    mpz_clear(product);
    return valid;
}

static bool external_leaf(mpz_array_t* factors, uint32_array_t* multis, const mpz_t n,
                          factoring_mode_t mode) {
    // The fixed embedded implementation documents its input limit as 512 bits.
    if (mpz_sizeinbase(n,2)>512) return false;
    LE_COUNT(LE_ATTEMPT);
#ifdef EXTERNAL_LEAF_CHECK
    mpz_t g;
    mpz_init(g);
    mpz_primorial_ui(g,997);
    mpz_gcd(g,g,n);
    if (mpz_cmp_ui(g,1)!=0) abort();
    LE_COUNT(LE_TRIAL_GCD);
    mpz_clear(g);
#endif
    uint32_t count=0;
    mpz_t *parts=gmp_siqs(n,&count,1000,0);
    bool valid=leaf_partition(n,parts,count);
    if (!valid) {
        if (parts!=NULL && count==1 && mpz_cmp(parts[0],n)==0) LE_COUNT(LE_NOSPLIT);
        else LE_COUNT(LE_BAD);
        if (parts!=NULL) gmp_siqs_free(parts,count);
        return false;
    }
    mpz_array_t* found=alloc_mpz_array(count);
    for (uint32_t i=0;i<count;i++) {
        append_mpz_to_array(found,parts[i]);
#ifdef EXTERNAL_LEAF_CHECK
        mpz_t gcd;
        mpz_init(gcd);
        mpz_gcd(gcd,n,parts[i]);
        if (mpz_cmp(gcd,parts[i])!=0) abort();
        LE_COUNT(LE_DIVISOR_GCD);
        if (!mpz_probab_prime_p(parts[i],25)) LE_COUNT(LE_COMPOSITE);
        for (uint32_t j=0;j<i;j++) {
            mpz_gcd(gcd,parts[j],parts[i]);
            if (mpz_cmp_ui(gcd,1)>0) LE_COUNT(LE_OVERLAP);
        }
        mpz_clear(gcd);
#endif
        LE_COUNT(LE_PARTS);
    }
    gmp_siqs_free(parts,count);
    uint32_t old_f=factors->length;
    uint32_t old_m=multis!=NULL ? multis->length : 0;
    ecode_t code=add_found(factors,multis,found,n,mode);
    free_mpz_array(found);
    if (code!=(ecode_t)mode_to_outcome[mode]) {
        factors->length=old_f;
        if (multis!=NULL) multis->length=old_m;
        LE_COUNT(LE_RECURSE_FAILED);
        return false;
    }
    LE_COUNT(LE_SPLIT);
    return true;
}
