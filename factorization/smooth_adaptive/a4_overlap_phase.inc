        int overlap=0, tail_ok=1;
        uint64_t phase=0, tail_begin=0, tail_end=0, fallback_begin=0, fallback_end=0;
        if (verifier.initialized && verifier.policy==A4_OVERLAP24 &&
            (mode=='f' ? out.len!=0 : mpz_cmp_ui(r,1)>0)) {
            phase=now(CLOCK_MONOTONIC);
            overlap=a4_overlap_begin(&verifier,out.e);
            if (overlap<0) return 4;
            if (overlap && verifier.spans) tail_begin=now(CLOCK_MONOTONIC);
        }
        if (mode!='f' && mpz_cmp_ui(r,1)>0) {
            if (mpz_cmp_ui(r,LIMIT)<=0) { tail_ok=0; goto verify_done; }
            t=now(CLOCK_MONOTONIC);
            int v=decide(r); calls++;
            primality=now(CLOCK_MONOTONIC)-t;
            if (accepted(v)) {
                if (!record(&out,r,1)) { tail_ok=0; goto verify_done; }
                residual_ok=1;
            } else if (v==0) {
                rejects++;
                fallback_begin=now(CLOCK_MONOTONIC);
                int complete=full(general,r,record,&out);
                fallback_end=now(CLOCK_MONOTONIC);
                extra_time=fallback_end-fallback_begin;
                if (!complete || !out.len) { tail_ok=0; goto verify_done; }
            } else { tail_ok=0; goto verify_done; }
        }
        t=now(CLOCK_MONOTONIC);
        if (!overlap) {
            if (!a4_small_factors(&verifier,out.e)) return 4;
            calls+=verifier.caller_calls+verifier.helper_calls;
        }
        for (size_t i=residual_ok;i<out.len;i++) {
            if (!accepted(decide(out.extra[i].p))) { tail_ok=0; break; }
            calls++;
        }
        primality+=now(CLOCK_MONOTONIC)-t;
verify_done:
        if (overlap) {
            if (verifier.spans) tail_end=now(CLOCK_MONOTONIC);
            int helper_ok=a4_overlap_join(&verifier);
            calls+=verifier.helper_calls;
            primality=now(CLOCK_MONOTONIC)-phase-extra_time;
            if (!helper_ok) return 4;
        }
        if (!tail_ok) return 4;
