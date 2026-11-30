/* Used only in the five-fixture diagnostic. The generated table contains the
 * input N and original full-row IDs; neither a factor of N nor a square root. */
#include "oracle_ids.h"

static const oracle_support_t *oracle_lookup(mpz_srcptr n) {
    char hex[54]; /* The longest fixture is 212 bits, hence 53 digits plus NUL. */
    if (mpz_sgn(n) <= 0 || mpz_sizeinbase(n, 2) > 212U) return NULL;
    mpz_get_str(hex, 16, n);
    for (size_t i = 0; i < sizeof(oracle_table)/sizeof(oracle_table[0]); i++)
        if (!strcmp(hex, oracle_table[i].hex)) return &oracle_table[i];
    return NULL;
}

static void oracle_add_row(siqs_ctx_t *ctx, uint32_t id) {
    siqs_bids_t *s = ctx->bids;
    if (id == 0) {
        const oracle_support_t *plan = oracle_lookup(ctx->n);
        if (!plan) croak("missing fixture row IDs");
        s->oracle_ids = plan->ids;
        s->oracle_count = plan->count;
        s->oracle_last = plan->ids[plan->count-1];
        if (s->oracle_last >= ctx->bids_cap || s->oracle_count > s->rows + 1U)
            croak("fixture exceeds ordinary relation support budget");
    }
    if (id < s->oracle_last) return;
    if (id != s->oracle_last || s->oracle_count == 0 || s->oracle_count > ctx->full_count)
        croak("inconsistent supplied dependency stop");
    for (uint32_t i = 0; i < s->oracle_count; i++) {
        uint32_t original = s->oracle_ids[i];
        if (original > id || (i && s->oracle_ids[i-1] >= original))
            croak("invalid original row ID");
        s->columns[i].orig = original;
        s->nullrows[i] = 1;
    }
    int all = 0;
    siqs_dependency_result_t classification = SIQS_DEPENDENCY_UNKNOWN;
    siqs_test_dependencies_classified(ctx, s->columns, s->oracle_count, s->nullrows,
                                      1, &all, &classification, NULL);
    if (!all || classification != SIQS_DEPENDENCY_NONTRIVIAL || !ctx->factor_found)
        croak("supplied dependency did not split this ordinary stream");
    s->dependencies++;
    s->useful++;
    siqs_bids_note_progress(ctx);
    if (!ctx->factor_found) croak("incomplete factor partition at supplied stop");
#ifdef ORACLE_DIAGNOSTIC
    fprintf(stderr,"ORACLE_CLASS %u %u %u\n",id,classification,s->oracle_count);
#endif
}
