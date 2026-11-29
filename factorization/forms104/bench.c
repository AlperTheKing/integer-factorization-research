#include "bench.h"
#include "stage.h"
#include "mix.h"

/* The comparator module owns all shared library and MPQS contexts. */
void moment_service(Word n, Factors *out, unsigned method);
const char *moment_service_name(unsigned method);
extern unsigned lp_policy;
static const unsigned controls[FORM_CONTROLS]={0,1,2,3,4,5,7,10};
static const char *const names[FORM_PATHS]={
    "forms-FLINT32","forms-word32","forms-word32-depth6","forms-word128",
    "forms-word32-stage2","forms-word32-twoforms","forms-word32-four-k",
    "forms-signed-mix","forms-word32-width"
};

const char *service_name(unsigned method)
{
    if (method >= FORM_METHODS) abort();
    return method < FORM_CONTROLS ? moment_service_name(controls[method]) : names[method-FORM_CONTROLS];
}

Word bench_try(Word n, unsigned path)
{
    switch (path) {
    case 0: return fs_split(n,1,0,32,0,0,NULL);
    case 1: case 8: return fs_split(n,1,0,32,0,1,NULL);
    case 2: return fs_split_depth(n,1,0,32,0,1,6,NULL);
    case 3: return fs_split(n,1,0,128,0,1,NULL);
    case 4: return fs_split(n,1,0,32,1024,1,NULL);
    case 5: {
        Word d=fs_split(n,1,0,32,0,1,NULL);
        return d ? d : fs_split(n,1,1,32,0,1,NULL);
    }
    case 6: {
        static const unsigned ks[]={1,3,5,7};
        for (unsigned j=0; j<4; ++j) {
            Word d=fs_split(n,ks[j],0,32,0,1,NULL);
            if (d) return d;
        }
        return 0;
    }
    case 7: return fs_mix(n,1,NULL);
    default: abort();
    }
}

/* A separate probe run uses the same small-factor and primality decisions.
   This flag is never set by a timed service. */
static int capture_residual;
static Word residual;
#ifdef FORMS_MATCHED_BENCH
int bench_skip_stage;
#endif

void portfolio_rough(Word n, Factors *out, unsigned path)
{
    if (capture_residual) {
        if (n > UINT64_MAX && !ecm_rough_prime(n)) residual=n;
        return;
    }
    if (n <= UINT64_MAX) {
        ecm_rough(n,out,1);
        return;
    }
    if (ecm_rough_prime(n)) {
        factor_add(out,n,1);
        return;
    }
    int fallback=path==8 ? 8 : 1;
    Word d;
#ifdef FORMS_MATCHED_BENCH
    d=bench_skip_stage ? 0 : bench_try(n,path);
#else
    d=bench_try(n,path);
#endif
    if (!d) {
        qs_policy_composite(n,out,fallback);
        return;
    }
    if (d<=1 || d>=n || n%d) abort();
    qs_policy_rough(d,out,fallback);
    qs_policy_rough(n/d,out,fallback);
}

Word bench_residual(Word n)
{
    Factors scratch={0};
    capture_residual=1;
    residual=0;
    batch_factor(&n,&scratch,1,0,20);
    capture_residual=0;
    return residual;
}

void service(Word n, Factors *out, unsigned method)
{
    if (!n || n>>104 || method>=FORM_METHODS) abort();
    if (method < FORM_CONTROLS) {
        moment_service(n,out,controls[method]);
        return;
    }
    lp_policy=1;  /* classical Pomerance score in recursive MPQS */
    out->count=0;
    batch_factor(&n,out,1,0,20+method-FORM_CONTROLS);
}
