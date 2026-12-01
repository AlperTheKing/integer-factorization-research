#include "fixtures.h"

int fixture_rank(unsigned idx, int allow_neg) {
    if (idx >= FIXTURE_COUNT) return 0;
    u256 n;
    memcpy(n.w, fixtures[idx], sizeof n.w);
    return choose_multiplier208(n, 32, allow_neg);
}

/* The digest records both factor-base membership and the orientation of each root. */
uint64_t fixture_base_hash(unsigned idx, int allow_neg) {
    if (idx >= FIXTURE_COUNT) return 0;
    u256 n;
    memcpy(n.w, fixtures[idx], sizeof n.w);
    int k = choose_multiplier208(n, 32, allow_neg);
    uint32_t mult = k < 0 ? (uint32_t)(-k) : (uint32_t)k;
    u256 kn = u256_mul_u64(n, mult);
    uint64_t fingerprint = UINT64_C(14695981039346656037);
    int fi = 2;
    for (int gi = 1; gi < g2_num_primes && fi < 500; ++gi) {
        uint32_t p = g2_primes[gi];
        uint32_t x = u256_mod_p_fast(kn,p,g2_p64[gi],g2_p128[gi],g2_p192[gi]);
        uint32_t root = 0;
        if (x) {
            if (k < 0) x = p - x;
#if defined(CHARACTER_ROOT)
            if (p < 16384) {
                root = character_root(x,p,(size_t)gi,g2_recip[gi]);
                if (!root) continue;
            } else
#endif
            {
                if (powmod64_u32(x,(p-1)/2,p) != 1) continue;
                root = tonelli_shanks32(x,p);
            }
        }
        fingerprint ^= (((uint64_t)p) << 32) | root;
        fingerprint *= UINT64_C(1099511628211);
        ++fi;
    }
    return fingerprint;
}

int fixture_work(unsigned idx, uint64_t *out) {
    if (idx >= FIXTURE_COUNT) return 0;
    u256 n;
    memcpy(n.w, fixtures[idx], sizeof n.w);
    vo_ctx208_t *cx = vo_ctx208_create();
    if (!cx) return 0;
    vo208_stats_t stats = {0};
    u256 f = vo_siqs208_factor(cx, n, &stats);
    vo_ctx208_destroy(cx);
    const uint64_t counters[] = {stats.families,stats.polys,stats.cands,stats.surv_cands,
        stats.full_rels,stats.lp1_rels,stats.lp2_rels,stats.lp2_splits,stats.lp_cycles,
        stats.deps_tested,stats.fb_size,stats.M,stats.n_tiles,(uint64_t)(int64_t)stats.mult_k};
    memcpy(out,counters,sizeof counters);
    memcpy(out+14,f.w,sizeof f.w);
    return !u256_is_zero(f);
}
