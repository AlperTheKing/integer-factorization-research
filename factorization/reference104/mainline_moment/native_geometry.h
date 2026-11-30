static void native_target(mpz_ptr out, const siqs_ctx_t *ctx) {
  if (ctx->params.bits >= 132 && ctx->params.bits <= 192) {
    _Static_assert(sizeof(unsigned long) >= 8, "fixed-scale GMP target needs 64-bit words");
    const int negative = mpz_sgn(ctx->kn) < 0;
#if NATIVE_MODEL == 2
    const unsigned long scale = negative ? 23311223704UL : 15434046384UL;
#else
    const unsigned long scale = negative ? 26807812258UL : 15553661061UL;
#endif
    /* floor(sqrt(|D|*(scale/1e10)^2)), with one exact square root. */
    mpz_abs(out, ctx->kn);
    mpz_mul_ui(out, out, scale);
    mpz_mul_ui(out, out, scale);
    mpz_sqrt(out, out);
    mpz_fdiv_q_ui(out, out, 10000000000UL);
  } else {
    mpz_mul_ui(out, ctx->kn, 2);
    mpz_sqrt(out, out);
  }
  mpz_fdiv_q_ui(out, out, ctx->params.half_interval);
  mpz_fdiv_q_ui(out, out, ctx->params.poly_d);
}

/* |B| <= h*A/2 in every q>=2 family. For X=M, the triangle inequality gives
 * |Q(x)| <= A*(2*d*M+h)^2/(4*d) + |kN|/(d*A). Bound its two terms
 * at the respective extreme A. This remains valid when D is negative,
 * the target scale changes, or a Gray-code B is outside [0,d*A]. */
static int native_sieve_norm(mpz_ptr upper, const siqs_ctx_t *ctx) {
  const unsigned q = ctx->params.q_count, d = ctx->params.poly_d;
  const unsigned m = ctx->params.half_interval;
  const unsigned factor = siqs_A_maximum_factor(ctx, q);
  if (!factor || q < 2 || !m || m > SIQS_HALF_INTERVAL_MAX ||
      (d != 1 && d != 2) || (d == 2 && mpz_fdiv_ui(ctx->kn,8) != 1) ||
      mpz_sgn(ctx->kn) == 0 || mpz_perfect_square_p(ctx->kn)) return 0;
  mpz_t target, amin, amax, t;
  mpz_inits(target, amin, amax, t, NULL);
  native_target(target, ctx);
  mpz_cdiv_q_ui(amin, target, factor);
  if (mpz_sgn(amin) == 0) {
    mpz_clears(target, amin, amax, t, NULL);
    return 0;
  }
  mpz_mul_ui(amax, target, factor);
  mpz_set_ui(upper, m);
  mpz_mul_ui(upper, upper, 2*d);
  mpz_add_ui(upper, upper, q + 2*(d-1));
  mpz_mul(upper, upper, upper);
  mpz_mul(upper, upper, amax);
  mpz_cdiv_q_ui(upper, upper, 4*d);
  mpz_mul_ui(amin, amin, d);
  mpz_abs(t, ctx->kn);
  mpz_cdiv_q(t, t, amin);
  mpz_add(upper, upper, t);
  if (d == 2) mpz_fdiv_q_2exp(upper, upper, 2);
  mpz_clears(target, amin, amax, t, NULL);
  return mpz_sgn(upper) > 0;
}
