/* Count actual polynomials, positions and survivors. No clocks in this driver. */
#include "kmpqs.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

unsigned lp_policy, lp_observed;
unsigned work_k, work_attempts, work_polys, work_hits;
unsigned long long work_positions;

int main(int argc, char **argv)
{
    if (argc != 2) return 2;
    char *end;
    unsigned long method = strtoul(argv[1], &end, 10);
    if (!*argv[1] || *end || method > 11) return 2;
    lp_policy = (unsigned)method;
    kmpqs_ctx_t *ctx = kmpqs_ctx_new();
    if (!ctx) return 2;
    mpz_t n;
    mpz_init(n);
    char hex[32];
    puts("n_hex\tk\tattempts\tpolynomials\tpositions\tsurvivors\tp_hex\tq_hex");
    while (fgets(hex,sizeof(hex),stdin)) {
        size_t len = strspn(hex, "0123456789abcdef");
        if (len < 18 || len > 26 || hex[len] != '\n' || hex[len+1] || mpz_set_str(n,hex,16)) return 2;
        work_k = work_attempts = work_polys = work_hits = lp_observed = 0;
        work_positions = 0;
        mpz_t *factors = NULL;
        int count = kmpqs_factor_ctx(ctx, n, 104, &factors);
        if (count != 2 || !factors || !work_attempts || !work_k ||
            (lp_policy && work_k != lp_observed)) return 2;
        gmp_printf("%Zx\t%u\t%u\t%u\t%llu\t%u\t%Zx\t%Zx\n", n, work_k,
                   work_attempts, work_polys, work_positions, work_hits, factors[0], factors[1]);
    }
    mpz_clear(n);
    kmpqs_ctx_free(ctx);
    return ferror(stdin) || fflush(stdout);
}
