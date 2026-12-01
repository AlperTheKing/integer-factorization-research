/* Read-only observer compiled into a scratch copy of vo_siqs208.c. */
static FILE *grid_rows, *grid_bases, *grid_rels;
static uint32_t grid_idx, grid_ordinal, grid_polys;
static int grid_all, grid_record;
static uint8_t grid_status[MAX2_W], grid_aux[MAX2_W];
static char grid_hexbuf[2U * MAX2_W];

int grid_open(const char *rows, const char *bases, const char *rels,
              uint32_t idx, uint32_t count, int all) {
    grid_idx = idx;
    grid_ordinal = 0;
    grid_polys = count;
    grid_all = all;
    grid_rows = fopen(rows, "wb");
    grid_bases = fopen(bases, "wb");
    grid_rels = fopen(rels, "wb");
    return grid_rows && grid_bases && grid_rels;
}

uint32_t grid_close(void) {
    if (fclose(grid_rows) != 0 || fclose(grid_bases) != 0 || fclose(grid_rels) != 0) abort();
    return grid_ordinal;
}

static void grid_hex(const uint8_t *v, uint32_t n) {
    static const char hex[] = "0123456789abcdef";
    for (uint32_t i = 0; i < n; ++i) {
        grid_hexbuf[i*2] = hex[v[i] >> 4];
        grid_hexbuf[i*2+1] = hex[v[i] & 15];
    }
    if (fwrite(grid_hexbuf, 2, n, grid_rows) != n) abort();
}

static void grid_int(i128 v) {
    char digits[42];
    char *end = digits + sizeof(digits);
    char *s = end;
    u128 x = v < 0 ? 0 - (u128)v : (u128)v;
    do { *--s = (char)('0' + x%10); x /= 10; } while (x);
    if (v < 0) *--s = '-';
    if (fwrite(s, 1, end-s, grid_rows) != (size_t)(end-s)) abort();
}

static void grid_start(const vo_ctx208_t *ctx, u256 N, int family, uint32_t poly,
                       int32_t k, u128 A, i128 B, i128 C, uint32_t M, uint32_t W,
                       uint32_t pmax, uint64_t l1, uint64_t l2, int maxlog, int two_lp) {
    uint32_t ord = grid_ordinal++;
    if (ord == 0) {
        for (int i=0; i<ctx->fb_size; ++i)
            fprintf(grid_bases,"%u\t%d\t%u\t%u\n",grid_idx,i,ctx->fb_p[i],(unsigned)ctx->fb_log[i]);
    }
    grid_record = grid_all;
    for (uint32_t j=0; j<4; ++j) {
        uint32_t first = j*grid_polys/4;
        if (ord == first || ord == first+1) grid_record = 1;
    }
    if (!grid_record) return;
    memset(grid_status,0,W);
    char decimal[80];
    u256_to_dec(N,decimal,sizeof(decimal));
    fprintf(grid_rows,"%u\t%s\t%u\t%d\t%u\t%d\t",grid_idx,decimal,ord,family,poly,k);
    grid_int((i128)A); fputc('\t',grid_rows); grid_int(B); fputc('\t',grid_rows); grid_int(C);
    fprintf(grid_rows,"\t%u\t%u\t%u\t%llu\t%llu\t%d\t%u\t%d\t%d\t%d\t",
            M,W,pmax,(unsigned long long)l1,(unsigned long long)l2,ctx->fb_size,
            ctx->sieve_start,maxlog,two_lp,MAX2_POLY_CANDS);
    grid_hex(ctx->sieve,W); fputc('\t',grid_rows);
    for (uint32_t i=0; i<W; ++i) grid_aux[i] = exact_para_at208(ctx,i);
    grid_hex(grid_aux,W); fputc('\t',grid_rows);
    for (uint32_t i=0; i<W; ++i) grid_aux[i] = (uint8_t)exact_tile_sum_at208(ctx,i);
    grid_hex(grid_aux,W); fputc('\t',grid_rows);
}

static void grid_end(uint32_t W) {
    if (grid_record) {
        grid_hex(grid_status,W);
        fputc('\n',grid_rows);
    }
}

static void grid_stored(uint32_t pos, uint32_t lp1, uint32_t lp2) {
    fprintf(grid_rels,"%u\t%u\t%u\t%u\t%u\n",grid_idx,grid_ordinal-1,pos,lp1,lp2);
    if (grid_record) grid_status[pos] |= lp2>1 ? 16 : (lp1>1 ? 8 : 4);
}
