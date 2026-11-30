/* Untimed bounded audit, included after native relation and sieve helpers. */
typedef unsigned __int128 theory_word;
typedef __int128 theory_signed;

static theory_signed theory_integer(mpz_srcptr n) {
    if (mpz_sizeinbase(n,2)>125) abort();
    theory_word value=0;
    size_t count=0;
    mpz_export(&value,&count,-1,sizeof(value),0,0,n);
    return mpz_sgn(n)<0 ? -(theory_signed)value : (theory_signed)value;
}

static theory_word theory_abs(theory_signed x) {
    return x<0 ? (theory_word)(-x) : (theory_word)x;
}

enum { TH_VARIANTS=9, TH_BLOCK=128 };
static unsigned char *theory_native_initial;
static void theory_capture_initial(const siqs_ctx_t *ctx) {
    if (theory_native_initial) abort();
    theory_native_initial=calloc(ctx->sieve_length,1);
    if (!theory_native_initial) abort();
    for (unsigned i=0;i<ctx->candidate_count;i++) {
        unsigned j=ctx->candidates[i].x+(int)ctx->params.half_interval;
        theory_native_initial[j]=1;
    }
}

static void theory_audit(siqs_ctx_t *ctx, const siqs_poly_t *poly) {
    static unsigned serial=0;
    const unsigned M=ctx->params.half_interval, length=2*M;
    const unsigned start=ctx->params.sieve_start;
    const unsigned stage_min=128U-siqs_physical_sieve_initial(ctx);
    const unsigned byte_base=siqs_sieve_byte_initial(ctx);
    const double scale=ctx->params.log_scale;
    if (ctx->params.max_large_primes!=1 || ctx->params.sieve_saturating ||
        ctx->params.large_prime_bound>=(uint64_t)ctx->largest_fb_prime*ctx->largest_fb_prime ||
        ctx->params.smooth_bound!=ctx->params.large_prime_bound || !start) abort();
    theory_signed a=theory_integer(poly->DA), b=theory_integer(poly->B), c=theory_integer(poly->C);
    if (a<=0 ||
        (theory_word)a>(((theory_word)1<<125)-1)/M/M ||
        theory_abs(b)>(((theory_word)1<<125)-1)/2/M) abort();
    theory_word *rest=calloc(length,sizeof(*rest));
    double *tiny_log=calloc(length,sizeof(*tiny_log));
    unsigned char *two_exp=calloc(length,1),*native=calloc(length,1);
    unsigned short *squares=calloc(length,sizeof(*squares));
    unsigned *odd_max=calloc(length,sizeof(*odd_max)),*odd_product=calloc(length,sizeof(*odd_product));
    if (!rest||!tiny_log||!two_exp||!squares||!native||!odd_max||!odd_product) abort();
    unsigned native_count=ctx->candidate_count;
    for (unsigned i=0;i<native_count;i++) native[ctx->candidates[i].x+(int)M]=1;
    for (unsigned j=0;j<length;j++) {
        int x=(int)j-(int)M;
        rest[j]=theory_abs((a*x+2*b)*x+c);
        if (!rest[j]) abort();
        odd_product[j]=odd_max[j]=1;
    }
    unsigned square_writes=0;
    unsigned max_small=1,max_odd=1;
    for (unsigned i=0;i<ctx->params.fb_size;i++) {
        if (i==start) {
            for (unsigned j=0;j<length;j++) tiny_log[j]=log((double)rest[j]);
        }
        unsigned p=ctx->prime[i],roots[]={ctx->root1[i],ctx->root2[i]};
        unsigned cap=p==3?4:p==5?3:p==7?2:0;
        if (cap && i<start) {
            unsigned power=1;
            for (unsigned z=0;z<cap;z++) power*=p;
            max_small*=power;
            if (power>max_odd) max_odd=power;
        }
        for (unsigned h=0; h<(roots[0]==roots[1]?1U:2U); h++) {
            for (unsigned j=roots[h]; j<length; j+=p) {
                theory_word v=rest[j];
                if (v%p) abort();
                unsigned e=0;
                do { v/=p; e++; } while (v%p==0);
                rest[j]=v;
                if (!i) two_exp[j]=e;
                if (i<start && cap) {
                    unsigned power=1;
                    for (unsigned z=0;z<e && z<cap;z++) power*=p;
                    odd_product[j]*=power;
                    if (power>odd_max[j]) odd_max[j]=power;
                }
                if (i>=start && e>=2) {
                    squares[j]+=ctx->fb[i].logp;
                    square_writes++;
                }
            }
        }
    }
    const double logref=0.5*siqs_log_mpz(ctx->kn)+log((double)M)+0.5*M_LN2;
    const double loglp=log((double)ctx->params.smooth_bound);
    const double omitted_two=ctx->fb[0].logp *
                            (ctx->params.poly_d==2 ? 2.0 : 0.5);
    unsigned count[TH_VARIANTS][8]={{0}};
    const char *names[]={"native","squares","block","block_two","union","fine_only",
                         "cert_two","cert_one_odd","cert_tiny"};
    unsigned total_true=0, native_first=0;
    double correction=0,required=0;
    for (unsigned j=0;j<length;j++) {
        if (j%TH_BLOCK==0) {
            unsigned end=j+TH_BLOCK<=length?j+TH_BLOCK:length;
            int x=(int)((j+end-1)/2)-(int)M;
            theory_word mid=theory_abs((a*x+2*b)*x+c);
            correction=scale*(log((double)mid)-logref);
            int lo=(int)j-(int)M,hi=(int)(end-1)-(int)M;
            theory_word left=theory_abs((a*lo+2*b)*lo+c),right=theory_abs((a*hi+2*b)*hi+c);
            theory_word upper=left>right?left:right;
            theory_signed vertex=-b/a;
            for (theory_signed z=vertex-1;z<=vertex+1;z++) {
                if (lo<=z && z<=hi) {
                    theory_word v=theory_abs((a*z+2*b)*z+c);
                    if (v>upper) upper=v;
                }
            }
            required=scale*(log((double)upper)-loglp)+1e-8;
        }
        if (ctx->sieve[j]<byte_base) abort();
        unsigned score=ctx->sieve[j]-byte_base,e=two_exp[j]>8?8:two_exp[j];
        double two=ctx->fb[0].logp*(double)e-omitted_two;
        int old=score>=stage_min;
        if (old!=theory_native_initial[j]) abort();
        int arch=(double)score>=stage_min+correction;
        int adjusted=(double)score>=stage_min+correction-two;
        const unsigned td=1U<<e;
        unsigned known[]={td,td*odd_max[j],td*odd_product[j]};
        unsigned limit[]={256,256*max_odd,256*max_small};
        int pass[]={old,score+squares[j]>=stage_min,arch,adjusted,old||adjusted,1,old,old,old};
        for (unsigned z=0;z<3;z++) {
            if (old) continue;
            if (score>=required-scale*log((double)limit[z])) {
                count[6+z][7]++;
                if (score>=required-scale*log((double)known[z])) pass[6+z]=1;
            }
        }
        double margin=(double)score-scale*(tiny_log[j]-loglp);
        /* If the independent approximation is near the native binary64
           boundary, recompute its own actual mantissa-log definition. */
        if (fabs(margin)<1e-8 || fabs(margin+squares[j])<1e-8) {
            int x=(int)j-(int)M;
            mpz_t q;
            mpz_init(q);
            theory_word full=theory_abs((a*x+2*b)*x+c);
            mpz_import(q,1,-1,sizeof(full),0,0,&full);
            for (unsigned i=0;i<start;i++) {
                unsigned p=ctx->prime[i];
                if (mpz_divisible_ui_p(q,p)) siqs_remove_ui(q,p);
            }
            margin=(double)score-scale*(siqs_log_mpz(q)-loglp);
            mpz_clear(q);
        }
        int baseline=old && margin>=0;
        if (baseline!=native[j]) abort();
        native_first+=old;
        int full=rest[j]==1;
        int eligible=full || (rest[j]>ctx->largest_fb_prime && rest[j]<=ctx->params.large_prime_bound);
        total_true+=eligible;
        unsigned mask=0;
        for (unsigned v=0;v<TH_VARIANTS;v++) {
            int fine=pass[v] && (margin+(v==1?squares[j]:0))>=0;
            if (v>=6 && !old && pass[v] && !fine) abort();
            if (fine) mask |= 1U<<v;
            count[v][0]+=pass[v];
            count[v][1]+=fine;
            count[v][2]+=fine&&eligible;
            count[v][3]+=fine&&full;
            count[v][4]+=fine&&!baseline&&eligible;
            count[v][5]+=!fine&&baseline&&eligible;
            count[v][6]+=fine&&eligible&&!full;
        }
        if (eligible) printf("ROW %u %u %llu %u\n",serial,j,(unsigned long long)rest[j],mask);
    }
    if (count[0][1]!=native_count || count[0][0]!=native_first) abort();
    for (unsigned v=0;v<TH_VARIANTS;v++)
        printf("AUDIT %u %s %u %u %u %u %u %u %u %u %u %u %u %u %u\n",serial,names[v],
               length,start,ctx->prime[start],square_writes,total_true,count[v][0],count[v][1],
               count[v][2],count[v][3],count[v][4],count[v][5],count[v][6],count[v][7]);
    free(rest);free(tiny_log);free(two_exp);free(squares);free(native);free(odd_max);free(odd_product);
    free(theory_native_initial);theory_native_initial=NULL;
    if (++serial>=(unsigned)atoi(getenv("THEORY_POLYS"))) { fflush(stdout); exit(0); }
}
