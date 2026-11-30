    /* The timer begins before native dispatch. Enter here with its fully initialized sieve. */
    extern unsigned prefix_target;
    extern int prefix_trace;
    extern uint64_t prefix_before_fills, prefix_after_fills, prefix_now(void);
    if (prefix_target && !prefix_after_fills) {
        siqs_sieve_t *s = context->sieve;
        if (s->nchunks != 1) abort();
        uint32_t width = s->endlast + 1;
        prefix_before_fills = prefix_now();
        for (unsigned i = 0; i < prefix_target; ++i) {
            if (fill_sieve(s) != SUCCESS || s->scan_begin != 0) abort();
            if (prefix_trace) {
                int next = s->next_chunkno_to_fill;
                if (next != 2 && next != -2) abort();
                gmp_fprintf(stderr, "H %Zx %u %d %u %u %u %Zx %Zx %Zx\n",
                            context->n, i+1, next>0 ? 1 : -1, width, s->threshold,
                            (unsigned)s->poly->q2, s->poly->a, s->poly->b, s->poly->c);
            }
            /* The optimistic oracle consumes every byte without scanning it. */
            s->scan_begin = width;
        }
        prefix_after_fills = prefix_now();
        /* Outside the prefix timer, restore the original sieve for an actual complete search. */
        free_siqs_sieve(s);
        context->sieve = alloc_siqs_sieve(context->kn, context->factor_base,
            context->log_factor_base, context->sqrtm_pi, width, context->params->extra_primes_in_a);
        set_siqs_sieve_threshold(context->sieve, context->params->threshold);
    }
