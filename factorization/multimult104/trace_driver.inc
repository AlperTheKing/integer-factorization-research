unsigned mm_rank, mm_count;

unsigned trace_count(void) { return ordinal; }

int main(int argc, char **argv)
{
    if (argc != 2 || sscanf(argv[1], "%u", &mm_rank) != 1 || !mm_rank || mm_rank > 4)
        return 2;
    void *small = kmpqs1_ctx_new(), *large = kmpqs3_ctx_new();
    if (!small || !large) abort();
    mpz_t n, product;
    mpz_inits(n, product, NULL);
    char line[256], hex[32];
    if (!fgets(line, sizeof(line), stdin)) return 1;
    while (fgets(line, sizeof(line), stdin)) {
        unsigned seed, id, bits;
        if (sscanf(line, "%u %u %u %31s", &seed, &id, &bits, hex) != 4 ||
            mpz_set_str(n, hex, 16) || bits < 72 || bits > 104 || mpz_sizeinbase(n, 2) != bits)
            abort();
        printf("I %u %u %u %s\n", seed, id, bits, hex);
        ordinal = lp_observed = mm_count = 0;
        mpz_t *factors = NULL;
        int result = bits <= KMPQS1_MAX_BITS ? kmpqs1_run(small, n, 104, &factors)
                                             : kmpqs3_run(large, n, 104, &factors);
        if (result == 2) {
            if (!factors || mpz_cmp_ui(factors[0], 1) <= 0 || mpz_cmp_ui(factors[1], 1) <= 0)
                abort();
            mpz_mul(product, factors[0], factors[1]);
            if (mpz_cmp(product,n)) abort();
            unsigned hi=mpz_cmp(factors[0],factors[1])>0 ? 0 : 1;
            gmp_printf("Z solved %u %u %Zx %Zx\n", ordinal, lp_observed, factors[1-hi], factors[hi]);
        } else if (result == -71 && ordinal == 128) {
            printf("Z cap %u %u\n", ordinal, lp_observed);
        } else if (result == -4) {
            printf("Z exhausted %u %u\n", ordinal, lp_observed);
        } else if (result == -70 && ordinal == 0 && mm_rank > mm_count) {
            printf("Z unavailable 0 0\n");
        } else {
            printf("Z error_%d %u %u\n", result, ordinal, lp_observed);
        }
    }
    kmpqs1_ctx_free(small);
    kmpqs3_ctx_free(large);
    mpz_clears(n, product, NULL);
    return ferror(stdin) || fflush(stdout);
}
