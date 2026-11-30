        {
            uint64_t lower=ctx->largest_fb_prime,upper=ctx->params.large_prime_bound;
            uint64_t left=0,right=0;
            if (eligible) {
                left=1;right=(uint64_t)rest[j];
            } else if (rest[j]>(theory_word)lower*lower && rest[j]<=(theory_word)upper*upper) {
                if (rest[j]>UINT64_MAX) abort();
                uint64_t residual=(uint64_t)rest[j];
                n_factor_t f;
                n_factor_init(&f);
                n_factor(&f,residual,1);
                if (n_factor_evaluate(&f)!=residual) abort();
                if (f.num==1 && f.exp[0]==2) {
                    left=right=f.p[0];
                } else if (f.num==2 && f.exp[0]==1 && f.exp[1]==1) {
                    left=f.p[0]<f.p[1]?f.p[0]:f.p[1];
                    right=residual/left;
                }
                if (left && (left<=lower || right>upper)) left=right=0;
                if (left && (!n_is_prime(left)||!n_is_prime(right))) abort();
            }
            if (left) printf("LP %u %u %llu %llu %llu %llu %d %d\n",serial,j,
                (unsigned long long)lower,(unsigned long long)upper,(unsigned long long)left,
                (unsigned long long)right,old,baseline);
        }
