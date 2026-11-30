/* Fixed 997-bound reference extractors. The build copies the archived source
 * and widens its exponent representation to the common uint32_t ABI. */
#define SMOOTH_STAGE
#include "pilot.c"
#include <pthread.h>
#include "tree.h"
#include "ref_prime_index.h"

void limb_init(void);
void limb_factor_range(uint32_t [], mpz_ptr, mpz_srcptr, unsigned shard, unsigned parts);
void support_init(void);
void support_factor_range(uint32_t [], mpz_ptr, mpz_srcptr, int carry, mpz_ptr quotient,
                          unsigned shard, unsigned parts);

enum reference_id { WORD_BLOCK, CUBE_BLOCK, LIMB_SQUARE, CARRY, FLINT_TRIAL, FLINT_GENERAL,
                    SUPPORT_TREE, GMP_PLAIN, FLINT_RANGE, SUPPORT_REMAINDER, SPLIT_SQUARE,
                    SPLIT_CARRY, NUM_REFERENCES };
typedef struct {
    unsigned method;
    mpz_t scratch;
    fmpz_factor_t fac;
    fmpz_t product;
    pthread_t thread;
    pthread_mutex_t lock;
    pthread_cond_t signal;
    int pending, stop;
    mpz_srcptr input;
    mpz_t helper_result, helper_scratch;
    uint32_t helper_exp[PRIME_COUNT];
} ref_context;

static pthread_once_t common_once=PTHREAD_ONCE_INIT, limb_once=PTHREAD_ONCE_INIT,
        support_once=PTHREAD_ONCE_INIT, tree_once=PTHREAD_ONCE_INIT;
static pthread_mutex_t tree_lock=PTHREAD_MUTEX_INITIALIZER;

static void extract_shard(const ref_context *ctx, uint32_t *exps, mpz_ptr residual, mpz_srcptr n,
                          mpz_ptr scratch, unsigned shard, unsigned parts)
{
    if (ctx->method == SPLIT_SQUARE || ctx->method == LIMB_SQUARE)
        limb_factor_range(exps,residual,n,shard,parts);
    else
        support_factor_range(exps,residual,n,ctx->method != SUPPORT_REMAINDER,scratch,shard,parts);
}

static void *serve(void *arg)
{
    ref_context *ctx=arg;
    pthread_mutex_lock(&ctx->lock);
    for (;;) {
        while (!ctx->pending && !ctx->stop) pthread_cond_wait(&ctx->signal,&ctx->lock);
        if (ctx->stop) break;
        mpz_srcptr n=ctx->input;
        pthread_mutex_unlock(&ctx->lock);
        extract_shard(ctx,ctx->helper_exp,ctx->helper_result,n,ctx->helper_scratch,1,2);
        pthread_mutex_lock(&ctx->lock);
        ctx->pending=0;
        pthread_cond_signal(&ctx->signal);
    }
    pthread_mutex_unlock(&ctx->lock);
    return NULL;
}

void *sa_ref_new(unsigned method)
{
    if (method >= NUM_REFERENCES) return NULL;
    ref_context *ctx=calloc(1,sizeof(*ctx));
    if (!ctx) return NULL;
    ctx->method=method;
    if (method==LIMB_SQUARE || method==SPLIT_SQUARE) pthread_once(&limb_once,limb_init);
    else if (method==CARRY || method==SPLIT_CARRY || method==SUPPORT_REMAINDER)
        pthread_once(&support_once,support_init);
    else if (method==SUPPORT_TREE) pthread_once(&tree_once,tree_init);
    else if (method==WORD_BLOCK || method==CUBE_BLOCK || method==GMP_PLAIN)
        pthread_once(&common_once,setup);
    mpz_init(ctx->scratch);
    fmpz_factor_init(ctx->fac);
    fmpz_init(ctx->product);
    if (method==SPLIT_SQUARE || method==SPLIT_CARRY) {
        if (pthread_mutex_init(&ctx->lock,NULL)) goto fail;
        if (pthread_cond_init(&ctx->signal,NULL)) {
            pthread_mutex_destroy(&ctx->lock);
            goto fail;
        }
        mpz_inits(ctx->helper_result,ctx->helper_scratch,NULL);
        if (pthread_create(&ctx->thread,NULL,serve,ctx)) {
            mpz_clears(ctx->helper_result,ctx->helper_scratch,NULL);
            pthread_cond_destroy(&ctx->signal);
            pthread_mutex_destroy(&ctx->lock);
            goto fail;
        }
    }
    return ctx;
fail:
    fmpz_clear(ctx->product);
    fmpz_factor_clear(ctx->fac);
    mpz_clear(ctx->scratch);
    free(ctx);
    return NULL;
}

void sa_ref_free(void *arg)
{
    ref_context *ctx=arg;
    if (!ctx) return;
    if (ctx->method==SPLIT_SQUARE || ctx->method==SPLIT_CARRY) {
        pthread_mutex_lock(&ctx->lock);
        ctx->stop=1;
        pthread_cond_signal(&ctx->signal);
        pthread_mutex_unlock(&ctx->lock);
        pthread_join(ctx->thread,NULL);
        mpz_clears(ctx->helper_result,ctx->helper_scratch,NULL);
        pthread_cond_destroy(&ctx->signal);
        pthread_mutex_destroy(&ctx->lock);
    }
    fmpz_clear(ctx->product);
    fmpz_factor_clear(ctx->fac);
    mpz_clear(ctx->scratch);
    free(ctx);
}

static int extract_flint(ref_context *ctx, mpz_srcptr n, uint32_t *exps, mpz_ptr residual)
{
    fmpz_t view;
    fmpz_init_set_readonly(view,n);
    int complete=1;
    if (ctx->method==FLINT_RANGE)
        complete=fmpz_factor_trial_range(ctx->fac,view,0,PRIME_COUNT);
    else if (ctx->method==FLINT_TRIAL)
        complete=fmpz_factor_trial(ctx->fac,view,PRIME_COUNT);
    else
        fmpz_factor(ctx->fac,view);
    fmpz_clear_readonly(view);
    if (ctx->fac->sign!=1) return 0;
    memset(exps,0,PRIME_COUNT*sizeof(*exps));
    slong used=ctx->fac->num;
    if (complete) mpz_set_ui(residual,1);
    else if (ctx->method==FLINT_TRIAL) {
        if (used<1 || ctx->fac->exp[used-1]!=1) return 0;
        fmpz_get_mpz(residual,ctx->fac->p + --used);
    } else if (!used) mpz_set(residual,n);
    else {
        fmpz_factor_expand(ctx->product,ctx->fac);
        if (fmpz_abs_fits_ui(ctx->product)) mpz_divexact_ui(residual,n,fmpz_get_ui(ctx->product));
        else {
            fmpz_get_mpz(ctx->scratch,ctx->product);
            mpz_divexact(residual,n,ctx->scratch);
        }
    }
    for (slong j=0;j<used;j++) {
        const fmpz *p=ctx->fac->p+j;
        const ulong e=ctx->fac->exp[j];
        if (fmpz_cmp_ui(p,BOUND)>0) {
            if (!complete) return 0;
            fmpz_get_mpz(ctx->scratch,p);
            mpz_pow_ui(ctx->scratch,ctx->scratch,e);
            mpz_mul(residual,residual,ctx->scratch);
        } else {
            int i=(int)ref_prime_id[fmpz_get_ui(p)]-1;
            if (i<0 || !e || e>UINT32_MAX || exps[i]) return 0;
            exps[i]=(uint32_t)e;
        }
    }
    return 1;
}

int sa_ref_full(void *arg, mpz_srcptr n, int (*visit)(void *,mpz_srcptr,unsigned long), void *user)
{
    ref_context *ctx=arg;
    if (!ctx || ctx->method!=FLINT_GENERAL || !n || mpz_sgn(n)<=0 || !visit) return 0;
    fmpz_t view;
    fmpz_init_set_readonly(view,n);
    fmpz_factor(ctx->fac,view);
    fmpz_clear_readonly(view);
    if (ctx->fac->sign!=1) return 0;
    for (slong j=0;j<ctx->fac->num;j++) {
        if (!ctx->fac->exp[j]) return 0;
        fmpz_get_mpz(ctx->scratch,ctx->fac->p+j);
        if (!visit(user,ctx->scratch,ctx->fac->exp[j])) return 0;
    }
    return 1;
}

int sa_ref_extract(void *arg, mpz_srcptr n, uint32_t *exps, mpz_ptr residual, unsigned workers)
{
    ref_context *ctx=arg;
    if (!ctx || !n || !exps || !residual || n==residual || !workers || workers>2 || mpz_sgn(n)<=0)
        return 0;
    /* Within the supported domain all 168 exponents fit the public output. */
    if (mpz_sizeinbase(n,2)>UINT32_MAX) return 0;
    unsigned method=ctx->method;
    if (method==FLINT_GENERAL || method==FLINT_TRIAL || method==FLINT_RANGE)
        return extract_flint(ctx,n,exps,residual);
    if (method==SUPPORT_TREE) {
        pthread_mutex_lock(&tree_lock);
        tree_factor(exps,residual,n);
        pthread_mutex_unlock(&tree_lock);
    } else if (method==WORD_BLOCK || method==CUBE_BLOCK || method==GMP_PLAIN) {
        memset(exps,0,PRIME_COUNT*sizeof(*exps));
        Input x;
        x.n[0]=*n;
        factor_gmp(method==GMP_PLAIN ? STRAIGHT : method==WORD_BLOCK ? BLOCK : VALUATION_BLOCK,
                   residual,&x,exps);
    } else if (workers==2 && (method==SPLIT_SQUARE || method==SPLIT_CARRY)) {
        pthread_mutex_lock(&ctx->lock);
        ctx->input=n;
        ctx->pending=1;
        pthread_cond_signal(&ctx->signal);
        pthread_mutex_unlock(&ctx->lock);
        extract_shard(ctx,exps,residual,n,ctx->scratch,0,2);
        pthread_mutex_lock(&ctx->lock);
        while (ctx->pending) pthread_cond_wait(&ctx->signal,&ctx->lock);
        pthread_mutex_unlock(&ctx->lock);
        /* The two omitted smooth divisors have disjoint prime supports. */
        mpz_gcd(residual,residual,ctx->helper_result);
        for (unsigned i=0;i<PRIME_COUNT;i++) exps[i]+=ctx->helper_exp[i];
    } else extract_shard(ctx,exps,residual,n,ctx->scratch,0,1);
    return 1;
}
