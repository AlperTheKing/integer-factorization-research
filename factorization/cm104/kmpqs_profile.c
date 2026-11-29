/* Input and certified result reconciliation are handled by kmpqs_profile.py. */
#include "kmpqs_profile.h"
#include "kmpqs.h"
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct qp_stats qp;

#ifdef __APPLE__
static mach_timebase_info_data_t tb;
static uint64_t ns(uint64_t ticks) { return (uint64_t)((__uint128_t)ticks * tb.numer / tb.denom); }
#else
static uint64_t ns(uint64_t ticks) { return ticks; }
#endif

int main(void)
{
#ifdef __APPLE__
    if (mach_timebase_info(&tb) != KERN_SUCCESS || !tb.denom) return 2;
#endif
    kmpqs_ctx_t *ctx = kmpqs_ctx_new();
    if (!ctx) return 2;
    mpz_t n;
    mpz_init(n);
    mpz_t *factors = NULL;
    /* Exactly the two warm-up values used by batch104/qs.c. */
    mpz_ui_pow_ui(n, 2, 61);
    mpz_sub_ui(n, n, 1);
    mpz_mul_ui(n, n, 65537);
    (void)kmpqs_factor_ctx(ctx, n, 104, &factors);
    mpz_mul_ui(n, n, 67108859);
    (void)kmpqs_factor_ctx(ctx, n, 104, &factors);

    puts("n_hex\tbits\tkmpqs_variant\tattempts\tpolynomials\tscan_survivors\tfinal_calls"
         "\tlast_fb\tlast_sievelen\tlast_full\tlast_partial\tlast_combined"
         "\ttotal_ns\tsetup_ns\tfactor_base_ns\tpoly_setup_ns\tnext_poly_ns\tsieve_ns"
         "\tscan_ns\trelation_ns\tmatrix_init_ns\tfinal_excl_echelon_ns\techelon_ns\tfactors_hex");
    char line[32];
    while (fgets(line, sizeof(line), stdin)) {
        size_t k = strcspn(line, "\n");
        if (!k || k > 26 || line[k] != '\n') return 2;
        line[k] = 0;
        if (strspn(line, "0123456789abcdef") != k || mpz_set_str(n, line, 16)) return 2;
        size_t bits = mpz_sizeinbase(n, 2);
        if (bits < 72 || bits > 104) return 2;
        memset(&qp, 0, sizeof(qp));
        factors = NULL;
        uint64_t start = qp_clock();
        int count = kmpqs_factor_ctx(ctx, n, 104, &factors);
        uint64_t elapsed = qp_clock() - start;
        if (count != 2 || !factors || qp.ticks[QP_FINAL] < qp.ticks[QP_ECHELON]) {
            fprintf(stderr, "unexpected KMPQS result %d for %s\n", count, line);
            return 2;
        }
        qp.ticks[QP_FINAL] -= qp.ticks[QP_ECHELON];
        printf("%s\t%zu\t%u\t%u\t%u\t%u\t%u\t%u\t%u\t%u\t%u\t%u\t%" PRIu64,
               line, bits, qp.variant, qp.attempts, qp.polynomials, qp.survivors,
               qp.final_calls, qp.fb, qp.length, qp.full, qp.partial, qp.combined, ns(elapsed));
        for (unsigned i = 0; i < QP_PHASES; ++i) printf("\t%" PRIu64, ns(qp.ticks[i]));
        gmp_printf("\t%Zx,%Zx\n", factors[0], factors[1]);
    }
    if (ferror(stdin)) return 2;
    mpz_clear(n);
    kmpqs_ctx_free(ctx);
    return fflush(stdout) != 0;
}
