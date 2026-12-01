/* Observation state in a separate, fixed-fixture executable. */
static FILE *wide_base;
static uint32_t wide_index, wide_ord;
static uint8_t wide_flags[MAX2_W];
static uint64_t wide_residue[MAX2_W];
static uint32_t wide_lp1[MAX2_W], wide_lp2[MAX2_W];

static void wide_integer(i128 value) {
    char buf[42];
    char *s = buf + sizeof(buf);
    *--s = 0;
    u128 v = value < 0 ? 0 - (u128)value : (u128)value;
    do {
        *--s = (char)('0' + v % 10);
        v /= 10;
    } while (v);
    if (value < 0) *--s = '-';
    fputs(s, stdout);
}

static void wide_begin(vo_ctx208_t *ctx, int fam, unsigned poly, int k, u128 a,
                       i128 b, i128 c, unsigned m, unsigned w, unsigned pmax,
                       uint64_t l1, uint64_t l2) {
    if (wide_ord == 0) {
        fprintf(stderr,"plan %d %u %u %u %llu %llu %d\n",
                k,m,w,pmax,(unsigned long long)l1,(unsigned long long)l2,ctx->fb_size);
        for (int i = 0; i < ctx->fb_size; ++i)
            fprintf(wide_base,"%u\t%d\t%u\t%u\n",wide_index,i,ctx->fb_p[i],ctx->fb_log[i]);
    }
    printf("%u\t%d\t%u\t",wide_ord++,fam,poly);
    wide_integer((i128)a); putchar('\t');
    wide_integer(b); putchar('\t');
    wide_integer(c);
    for (int j = 0; j < ctx->n_poly_cands; ++j)
        wide_flags[ctx->cand_pos[j]] = 0;
}

/* Each native factor in a stored row must divide the two-limb norm part or
   the leading coefficient. Their product is the full, signed 200-bit square
   difference. Splitting the divisions avoids overflow during this audit. */
static void wide_validate(const vo_ctx208_t *ctx, const rel2_t *r, u128 a, i128 b,
                          i128 c, int64_t x) {
    i128 ux = (i128)(2*a)*x + b;
    i128 norm = x*((i128)(2*a)*x + 2*b) + c;
    u128 coeff = 2*a, value = norm < 0 ? 0-(u128)norm : (u128)norm;
    if (r->sign_neg != (norm < 0) || r->X != (ux < 0 ? 0-(u128)ux : (u128)ux)) abort();
    for (unsigned j = 0; j < (unsigned)r->fac_len+2; ++j) {
        uint32_t p, exp;
        if (j < r->fac_len) {
            uint32_t item = ctx->fac_pool[r->fac_off+j];
            if ((item>>8) >= (unsigned)ctx->fb_size) abort();
            p = ctx->fb_p[item>>8];
            exp = item & 255;
            if (p < 2 || exp == 0) abort();
        } else {
            p = j == r->fac_len ? r->lp1 : r->lp2;
            if (p == 1) continue;
            if (p == 0) abort();
            exp = 1;
        }
        while (exp--) {
            if (coeff % p == 0) coeff /= p;
            else if (value % p == 0) value /= p;
            else abort();
        }
    }
    if (coeff != 1 || value != 1) abort();
}

static void wide_end(vo_ctx208_t *ctx) {
    for (int col = 0; col < 5; ++col) {
        int first = 1;
        putchar('\t');
        for (int j = 0; j < ctx->n_poly_cands; ++j) {
            uint32_t pos = ctx->cand_pos[j];
            if (col && !(wide_flags[pos] & (1u << (col-1)))) continue;
            if (!first) putchar(',');
            first = 0;
            printf("%u",pos);
            if (col == 3) printf(":%llu",(unsigned long long)wide_residue[pos]);
            if (col == 4) printf(":%u:%u",wide_lp1[pos],wide_lp2[pos]);
        }
        if (first) putchar('-');
    }
    putchar('\n');
}
