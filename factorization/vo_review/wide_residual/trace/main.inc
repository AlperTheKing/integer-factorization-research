#include "numbers.h"
int main(int argc,char **argv) {
    if (argc != 3 || !argv[1][0] || argv[1][1] || argv[1][0] < '0' || argv[1][0] > '7')
        return 2;
    unsigned id = (unsigned)(argv[1][0]-'0');
#ifdef WIDE_OBSERVED
    wide_index = id;
    wide_base = fopen(argv[2],"w");
    if (!wide_base) return 3;
    puts("ordinal\tfamily\tsibling\ta\tb\tc\tcandidates\tsurvivors\tvisited\tclassified\tstored");
#endif
    vo_siqs208_global_init();
    vo_ctx208_t *ctx = vo_ctx208_create();
    if (!ctx) return 4;
    vo208_stats_t s;
    u256 g = vo_siqs208_factor(ctx,u256_from_dec(wide_moduli[id]),&s);
    char factor[85];
    u256_to_dec(g,factor,sizeof(factor));
    fprintf(stderr,"result %s %llu %llu %llu %llu %llu %llu %llu %llu %llu %llu\n",
            factor,(unsigned long long)s.families,(unsigned long long)s.polys,
            (unsigned long long)s.cands,(unsigned long long)s.surv_cands,
            (unsigned long long)s.full_rels,(unsigned long long)s.lp1_rels,
            (unsigned long long)s.lp2_rels,(unsigned long long)s.lp2_splits,
            (unsigned long long)s.lp_cycles,(unsigned long long)s.deps_tested);
    vo_ctx208_destroy(ctx);
#ifdef WIDE_OBSERVED
    if (fclose(wide_base)) return 5;
#endif
    return ferror(stdout) ? 6 : 0;
}
