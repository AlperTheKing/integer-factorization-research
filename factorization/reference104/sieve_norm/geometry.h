/* The sieve bytes and the logical score passed to the fine filter stay unchanged.
 * Compute each block threshold once before its scan. Every shift/carry below acts
 * within a byte as the low seven bits plus the splat are bounded by 254. */
extern void geometry_offsets(double,double,double,uint32_t,double,int8_t*);
static INLINE uint64_t geometry_word(uint64_t x,unsigned t,uint64_t delta) {
  const uint64_t hi=UINT64_C(0x8080808080808080);
  if (t==128U) return x & hi;
  const uint64_t mask=((x & ~hi)+delta)&hi;
  return t<128U ? mask|(x&hi) : mask&(x&hi);
}
static INLINE void geometry_word_hits(siqs_ctx_t *ctx,uint32_t pos,unsigned t) {
  for (unsigned j=0;j<8;j++) if (ctx->sieve[pos+j]>=t)
    siqs_add_gated_candidate(ctx,pos+j,t);
}
static void geometry_block(siqs_ctx_t *ctx,uint32_t pos,uint32_t end,unsigned t) {
  if (!t) {
    for (;pos<end;pos++) siqs_add_gated_candidate(ctx,pos,0);
    return;
  }
  const uint64_t repeat=UINT64_C(0x0101010101010101);
  uint64_t delta=(t<128U ? 128U-t : 256U-t)*repeat;
  while (end-pos>=32U) {
    uint64_t w[4];
    memcpy(w,ctx->sieve+pos,sizeof(w));
    uint64_t a=geometry_word(w[0],t,delta),b=geometry_word(w[1],t,delta);
    uint64_t c=geometry_word(w[2],t,delta),d=geometry_word(w[3],t,delta);
    if (a|b|c|d) {
      if (a) geometry_word_hits(ctx,pos,t);
      if (b) geometry_word_hits(ctx,pos+8U,t);
      if (c) geometry_word_hits(ctx,pos+16U,t);
      if (d) geometry_word_hits(ctx,pos+24U,t);
    }
    pos+=32;
  }
  for (;pos<end;pos++) if (ctx->sieve[pos]>=t) siqs_add_gated_candidate(ctx,pos,t);
}
static unsigned geometry_threshold(const siqs_ctx_t *ctx,int delta) {
  int raw=ctx->params.sieve_raw_scores;
  int base=raw ? 128-(int)siqs_physical_sieve_initial(ctx) : 128;
  int floor=raw ? 0 : (int)ctx->params.stage1_bias;
  int t=base+delta;
  return (unsigned)(t<floor ? floor : t>255 ? 255 : t);
}
static void geometry_find(siqs_ctx_t *ctx,siqs_poly_t *poly) {
  if (ctx->params.bits<132 || ctx->params.bits>192) {
    siqs_find_candidates(ctx);return;
  }
#if GEOMETRY_SHAPE
  if (poly->b_index==0 || !poly->geometry_ready) {
    geometry_offsets(mpz_get_d(poly->DA),mpz_get_d(poly->B),mpz_get_d(poly->C),
                     ctx->params.half_interval,ctx->params.log_scale,poly->geometry_delta);
    poly->geometry_ready=1;
  }
#endif
  siqs_clear_candidate_map(ctx);
  uint32_t lo=0;
  for (unsigned j=0;j<32;j++) {
    uint32_t hi=(uint32_t)((uint64_t)ctx->sieve_length*(j+1)/32);
    unsigned t=geometry_threshold(ctx,poly->geometry_delta[j]);
    geometry_block(ctx,lo,hi,t);
    lo=hi;
  }
  ctx->total_candidates+=ctx->candidate_count;
#ifdef GEOMETRY_QA
  geometry_verify(ctx,poly);
#endif
}
