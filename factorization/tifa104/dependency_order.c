extern uint8_t tifa_order_dense(const uint8_t*,const uint8_t*,size_t,int);
extern uint8_t tifa_order_sparse(const uint32_t*,const uint8_t*,size_t,int);

/* Called only after a trivial first gcd. All temporary state is local to this
   factorization. The first certifiably productive native dependency wins. */
static uint32_t jacobi_preferred(const mpz_t n, const mpz_array_t *xs,
        const decomp_t *exponents, const uint32_array_list_t *deps,
        const uint32_array_t *primes) {
    uint32_t preferred = 0;
    uint8_t *negative = tifa_malloc(exponents->nprimes * sizeof(*negative));
    uint8_t *cache = tifa_calloc(exponents->nrows, sizeof(*cache));
    for (uint32_t j=0; j<exponents->nprimes; ++j) {
        const int symbol = mpz_ui_kronecker(primes->data[j],n);
        if (!symbol) goto done;
        negative[j] = symbol < 0 ? UINT8_MAX : 0;
    }
    for (uint32_t k=1; k<deps->length; ++k) {
        const uint32_array_t *support = deps->data[k];
        unsigned parity = 0;
        for (uint32_t j=0; j<support->length; ++j) {
            const uint32_t i = support->data[j];
            if (!cache[i]) {
                const int symbol = mpz_jacobi(xs->data[i],n);
                if (exponents->dense) {
                    cache[i] = tifa_order_dense(exponents->dense->data[i],
                            negative,exponents->nprimes,symbol);
                } else {
                    const uint32_t from = exponents->starts[i];
                    const uint32_t count = exponents->starts[i+1] - from;
                    cache[i] = tifa_order_sparse(exponents->sorted+from,
                            negative,count,symbol);
                }
            }
            if (cache[i] == 3) goto done;
            parity ^= cache[i] - 1;
        }
        if (parity) {
            preferred = k;
            break;
        }
    }
done:
    free(cache);
    free(negative);
    return preferred;
}
