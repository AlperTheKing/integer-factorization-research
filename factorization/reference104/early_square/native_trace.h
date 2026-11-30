/* QA only: when requested, preserve a deep copy of each original full relation
 * at a deliberate first-solve miss and compare it on the next actual solve. */
static struct {
    uint32_t calls, count;
    siqs_full_relation_t *prefix;
} early_diagnostic;

static int early_check_solve(siqs_ctx_t *ctx) {
    uint32_t i, count=ctx->full_count;
    ++early_diagnostic.calls;
    if (early_diagnostic.prefix) {
        if (count<=early_diagnostic.count) croak("no new relations after missed solve");
        for (i=0;i<early_diagnostic.count;i++) {
            const siqs_full_relation_t *r=ctx->full[i];
            siqs_full_relation_t *s=&early_diagnostic.prefix[i];
            if (r->lp_packed || r->nfactors!=s->nfactors || mpz_cmp(r->y,s->y)!=0)
                croak("changed relation prefix after missed solve");
            for (uint32_t j=0;j<r->nfactors;j++)
                if (r->factors[j].row!=s->factors[j].row ||
                    r->factors[j].exponent!=s->factors[j].exponent)
                    croak("changed relation factor vector after missed solve");
            free(s->factors);
            mpz_clear(s->y);
        }
        fprintf(stderr,"SQ_PREFIX %u %u\n",early_diagnostic.count,count);
        free(early_diagnostic.prefix);
        early_diagnostic.prefix=NULL;
    }
    fprintf(stderr,"SQ_SOLVE %u %u\n",early_diagnostic.calls,count);
    if (early_diagnostic.calls!=1 || !getenv("EARLY_SQUARE_QA_MISS")) return 0;
    early_diagnostic.count=count;
    early_diagnostic.prefix=siqs_calloc(count,sizeof(*early_diagnostic.prefix));
    for (i=0;i<count;i++) {
        const siqs_full_relation_t *r=ctx->full[i];
        siqs_full_relation_t *s=&early_diagnostic.prefix[i];
        if (r->lp_packed) croak("unexpected archived 2LP relation in early-square QA");
        s->nfactors=r->nfactors;
        mpz_init_set(s->y,r->y);
        s->factors=siqs_malloc(siqs_array_size(r->nfactors+1U,sizeof(*s->factors)));
        memcpy(s->factors,r->factors,siqs_array_size(r->nfactors,sizeof(*s->factors)));
    }
    fprintf(stderr,"SQ_INJECTED_MISS %u\n",count);
    return 1;
}
