/* Test-only fixture in the native translation unit so the selector stays private. */
int dependency_order_test(void) {
    uint32_t primes[] = {2,13};
    uint32_array_t base = {.length=2,.data=primes};
    uint32_t first[] = {0}, productive[] = {1,2};
    uint32_array_t a = {.length=1,.data=first}, b = {.length=2,.data=productive};
    uint32_array_t *supports[] = {&a,&a,&b};
    uint32_array_list_t deps = {.length=3,.data=supports};
    mpz_array_t *xs = alloc_mpz_array(3);
    mpz_t n,tmp;
    mpz_inits(n,tmp,NULL);
    for (unsigned i=0;i<3;++i) {
        const long values[] = {76,-5,8};
        mpz_set_si(tmp,values[i]);
        append_mpz_to_array(xs,tmp);
    }
    for (unsigned sparse=0;sparse<2;++sparse) {
        decomp_t *d=alloc_decomp(3,2,sparse!=0);
        if (sparse) {
            append_to_decomp(d,1,0,2);
            append_to_decomp(d,1,1,1);
            append_to_decomp(d,2,1,1);
            sort_decomp(d);
        } else {
            d->dense->data[1][0]=2;
            d->dense->data[1][1]=1;
            d->dense->data[2][1]=1;
        }
        mpz_set_ui(n,77);
        /* Two negative rows give 52*13 = 26 squared. With xi=-5,8,
           gcd(-40-26,77)=11, so the second remaining dependency is productive. */
        supports[2]=&b;
        primes[1]=13;
        mpz_set_ui(xs->data[0],76);
        if (jacobi_preferred(n,xs,d,&deps,&base)!=2) return 1;
        supports[1]=&b; supports[2]=&a;
        if (jacobi_preferred(n,xs,d,&deps,&base)!=1) return 2;
        supports[1]=&a;
        mpz_set_ui(n,65); primes[1]=3; mpz_set_ui(xs->data[0],14);
        /* gcd(14-1,65)=13, but this dependence has label zero. */
        if (jacobi_preferred(n,xs,d,&deps,&base)!=0) return 3;
        primes[1]=13;
        if (jacobi_preferred(n,xs,d,&deps,&base)!=0) return 4;
        free_decomp(d);
    }
    free_mpz_array(xs);
    mpz_clears(n,tmp,NULL);
    return 0;
}
