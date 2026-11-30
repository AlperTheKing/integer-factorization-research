/* QA builds only. Separate one-input process per tape; scalar, int32 fields.
 * The GMP signed value uses mpz_out_raw's documented self-delimiting format. */
static void oracle_write_row(const siqs_ctx_t *ctx, const siqs_full_relation_t *r) {
    static FILE *tape;
    if (!tape) {
        const char *path=getenv("ORACLE_ROW_TRACE");
        if (!path || !(tape=fopen(path,"wb"))) croak("cannot open QA row tape");
    }
    uint32_t id=ctx->full_count-1U;
    if (r->lp_packed || fwrite(&id,sizeof(id),1,tape)!=1 || !mpz_out_raw(tape,r->y) ||
        fwrite(&r->nfactors,sizeof(r->nfactors),1,tape)!=1) croak("cannot write row");
    for (uint32_t j=0;j<r->nfactors;j++) {
        uint32_t data[2]={r->factors[j].row,r->factors[j].exponent};
        if (fwrite(data,sizeof(data),1,tape)!=1) croak("cannot write row factors");
    }
}
