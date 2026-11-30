/* QA only: independently evaluate the exact integer extrema of every family over
 * its sieve interval, then compare to the global odd-product certificate. */
#include <stdatomic.h>
enum { AUDIT_POLY, AUDIT_NEGATIVE, AUDIT_ROOTS, AUDIT_ENVELOPE, AUDIT_WITNESS,
       AUDIT_NEGATIVE_WITNESS, AUDIT_COUNT };
static _Atomic uint64_t native_counts[AUDIT_COUNT];
void native_audit(uint64_t *out) {
  for (unsigned i=0;i<AUDIT_COUNT;i++) out[i]=atomic_load(&native_counts[i]);
}
static void native_audit_poly(const siqs_ctx_t *ctx, const siqs_poly_t *p) {
  atomic_fetch_add(&native_counts[AUDIT_POLY],1);
  if (mpz_sgn(ctx->kn)<0) atomic_fetch_add(&native_counts[AUDIT_NEGATIVE],1);
  if (p->q_count<2) return;
  mpz_t bound, x, value, vertex;
  mpz_inits(bound,x,value,vertex,NULL);
  if (!native_sieve_norm(bound,ctx)) croak("audit: missing envelope");
  if (ctx->params.poly_d==2) mpz_mul_ui(bound,bound,4);
  mpz_neg(vertex,p->B);
  mpz_fdiv_q(vertex,vertex,p->DA);
  for (int which=0;which<4;which++) {
    long m=ctx->params.half_interval;
    if (which==0) mpz_set_si(x,-m);
    else if (which==1) mpz_set_si(x,m-1);
    else {
      mpz_set(x,vertex);
      if (which==3) mpz_add_ui(x,x,1);
      if (mpz_cmp_si(x,-m)<0 || mpz_cmp_si(x,m-1)>0) continue;
    }
    mpz_mul(value,p->DA,x);
    mpz_addmul_ui(value,p->B,2);
    mpz_mul(value,value,x);
    mpz_add(value,value,p->C);
    if (mpz_cmpabs(value,bound)>0) croak("audit: sieve envelope violated");
  }
  atomic_fetch_add(&native_counts[AUDIT_ENVELOPE],1);
  mpz_clears(bound,x,value,vertex,NULL);
}
static void native_audit_witness(const siqs_ctx_t *ctx, mpz_srcptr lhs, mpz_srcptr rhs) {
  mpz_t delta;
  mpz_init(delta);
  mpz_mul(delta,lhs,lhs);
  mpz_submul(delta,rhs,rhs);
  if (!mpz_divisible_p(delta,ctx->n)) croak("audit: dependency square congruence");
  atomic_fetch_add(&native_counts[AUDIT_WITNESS],1);
  if (mpz_sgn(ctx->kn)<0) atomic_fetch_add(&native_counts[AUDIT_NEGATIVE_WITNESS],1);
  mpz_clear(delta);
}
