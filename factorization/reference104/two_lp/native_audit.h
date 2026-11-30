  if (ctx->params.bits >= 144 && ctx->params.bits <= 192) {
    const siqs_parameters_t *p = &ctx->params;
    fprintf(stderr,
      "TWOLP %u %u %u %u %u %u %u %llu %llu %.17g %.17g %u"
      " %llu %llu %llu %llu %llu %llu %u %u %u %d\n",
      p->bits, ctx->nthreads, p->max_large_primes, p->q_count, p->fb_size,
      p->half_interval, ctx->largest_fb_prime, (unsigned long long)p->large_prime_bound,
      (unsigned long long)p->smooth_bound, p->sieve_hit_bound, p->sieve_hit_bound_nominal,
      ctx->use_bids, (unsigned long long)ctx->accepted_smooth,
      (unsigned long long)ctx->accepted_one_lp, (unsigned long long)ctx->accepted_two_lp,
      (unsigned long long)ctx->native_wide_pairs, (unsigned long long)ctx->native_pair_cycles,
      (unsigned long long)ctx->native_pair_dependencies,
      ctx->bids ? ctx->bids->dependencies : 0U,
      ctx->bids ? ctx->bids->useful : 0U, ctx->full_count, ctx->factor_found);
  }
