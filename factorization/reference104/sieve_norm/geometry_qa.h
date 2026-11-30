#include <stdatomic.h>
/* Only the first 32 real sieve arrays of this independent diagnostic DSO receive
 * the exhaustive per-cell check. Production builds contain none of this code. */
enum {G_ATTEMPTS,G_POLYS,G_CELLS,G_NATIVE,G_SELECTED,G_ADDED,G_LOST,G_RAW,G_BIASED,G_FLAT,G_N};
static _Atomic uint64_t geometry_records[G_N];
void geometry_audit(uint64_t *out) {
  for (unsigned i=0;i<G_N;i++) out[i]=atomic_load(&geometry_records[i]);
}
uint64_t geometry_test_word(uint64_t word,unsigned t) {
  if (t==0) return UINT64_C(0x8080808080808080);
  uint64_t d=UINT64_C(0x0101010101010101)*(t<128U?128U-t:256U-t);
  return geometry_word(word,t,d);
}
static void geometry_verify(siqs_ctx_t *ctx,siqs_poly_t *poly) {
  if (atomic_fetch_add(&geometry_records[G_ATTEMPTS],1)>=32) return;
  unsigned i=0,base=geometry_threshold(ctx,0),native=0,added=0,lost=0;
  for (unsigned j=0;j<32;j++) {
    int t=geometry_threshold(ctx,poly->geometry_delta[j]);
    size_t begin=(uint64_t)j*ctx->sieve_length/32, end=(uint64_t)(j+1)*ctx->sieve_length/32;
    for (size_t x=begin;x<end;x++) {
      unsigned physical=ctx->sieve[x],original=physical>=base,selected=physical>=(unsigned)t;
      native+=original;added+=selected && !original;lost+=original && !selected;
      if (selected) {
        unsigned logical=ctx->params.sieve_raw_scores ? physical : physical-ctx->params.stage1_bias;
        if (i>=ctx->candidate_count || ctx->candidates[i].x!=(int)x-(int)ctx->params.half_interval ||
            ctx->candidates[i].sieve_score!=logical) croak("geometry: scalar miss/score mismatch");
        i++;
      }
    }
  }
  if (i!=ctx->candidate_count) croak("geometry: extra candidate");
  atomic_fetch_add(&geometry_records[G_POLYS],1);atomic_fetch_add(&geometry_records[G_CELLS],ctx->sieve_length);
  atomic_fetch_add(&geometry_records[G_NATIVE],native);atomic_fetch_add(&geometry_records[G_SELECTED],i);
  atomic_fetch_add(&geometry_records[G_ADDED],added);atomic_fetch_add(&geometry_records[G_LOST],lost);
  atomic_fetch_add(&geometry_records[ctx->params.sieve_raw_scores ? G_RAW : G_BIASED],1);
#if !GEOMETRY_SHAPE
  /* Compare actual native find_candidates on the same plane, rather than its model. */
  size_t bytes=i*sizeof(uint64_t);
  uint64_t *save=siqs_malloc(bytes ? bytes : 1);
  for (unsigned k=0;k<i;k++) save[k]=((uint64_t)(uint32_t)ctx->candidates[k].x<<8)|ctx->candidates[k].sieve_score;
  ctx->total_candidates-=ctx->candidate_count;
  siqs_find_candidates(ctx);
  if (ctx->candidate_count!=i) croak("geometry: flat/native count");
  for (unsigned k=0;k<i;k++) {
    uint64_t code=((uint64_t)(uint32_t)ctx->candidates[k].x<<8)|ctx->candidates[k].sieve_score;
    if (code!=save[k]) croak("geometry: flat/native sequence");
  }
  free(save);
  atomic_fetch_add(&geometry_records[G_FLAT],1);
#endif
}
