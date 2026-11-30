/* Included inside TIFA's existing schedule translation unit, after next_level. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

extern int early_mode_decode(const unsigned char*, size_t);
extern int early_gmp_levels(mpz_ptr, mpz_srcptr, const uint32_t*, const uint32_t*,
                            uint32_t, int (*)(void), uint32_t*);
enum early_mode { EARLY_STOCK, EARLY_SKIP, EARLY_PM1, EARLY_GMP };
static int early_mode = EARLY_STOCK;

void early_setup(void) {
    const char *text = getenv("EARLY_FACTOR_MODE");
    if (text) early_mode = early_mode_decode((const unsigned char*)text,strlen(text));
    if (early_mode < 0) {
        fputs("EARLY_FACTOR_MODE accepts stock, skip, pm1 or ecm\n", stderr);
        exit(2);
    }
}

bool early_replace(mpz_srcptr n, double budget) {
    const size_t bits = mpz_sizeinbase(n, 2);
    return early_mode != EARLY_STOCK && tifa_threads()==1 && isfinite(budget)
           && bits>=65 && bits<=256;
}

#ifdef EARLY_AUDIT
static _Thread_local uint32_t early_curves;
static _Thread_local const char *early_stage;
#define EARLY_TRY() (++early_curves)
#define EARLY_STAGE(stage) (early_stage=(stage))
#else
#define EARLY_TRY() ((void)0)
#define EARLY_STAGE(stage) ((void)0)
#endif

static pthread_once_t early_pm1_once = PTHREAD_ONCE_INIT;
static mont_ecm_plan_t *early_pm1_plan;
static void early_pm1_init(void) {
    early_pm1_plan=alloc_mont_ecm_plan(PM1_B1, 50*PM1_B1);
}

static int early_stop(void) { return tifa_should_stop(); }

static bool early_alternative(mpz_ptr g, mpz_srcptr n, double budget, double max_bits) {
    if (early_mode == EARLY_SKIP) {
        EARLY_STAGE("skipped");
        return false;
    }
    pthread_once(&early_pm1_once, early_pm1_init);
    if (mont_pm1(g,n,2,early_pm1_plan)==1) {
        EARLY_STAGE("pm1");
        return true;
    }
    if (early_mode==EARLY_PM1) return false;
    /* next_level uses only nlevels of a schedule, plus its ordinary cost iterator. */
    ecm_schedule_t limit = {0};
    while (limit.nlevels<NLEVELS && levels[limit.nlevels].fbits-5 < max_bits) ++limit.nlevels;
    level_iter_t iter;
    init_level_iter(&iter,n,0,MIN((double)mpz_sizeinbase(n,2)/2,max_bits),budget,true,false);
    uint32_t bounds[NLEVELS], counts[NLEVELS], len=0, index;
    while (next_level(&iter,&limit,&index)) {
        bounds[len]=levels[index].b1;
        counts[len++]=iter.curves;
    }
    uint32_t tried=0;
    const int rc=early_gmp_levels(g,n,bounds,counts,len,early_stop,&tried);
#ifdef EARLY_AUDIT
    early_curves=tried;
#endif
    if (rc<0) {
        fputs("GMP-ECM library error\n", stderr);
        exit(2);
    }
    if (rc==1) EARLY_STAGE("ecm");
    return rc==1;
}

bool early_probe(mpz_ptr g, mpz_srcptr n, ecm_schedule_t *schedule, double budget,
                 double max_bits, bool replace) {
#ifdef EARLY_AUDIT
    early_curves=0;
    early_stage="miss";
#endif
    bool hit=replace ? early_alternative(g,n,budget,max_bits)
                     : ecm_schedule_prepass(g,n,schedule,budget,max_bits);
#ifdef EARLY_AUDIT
    if (hit && (mpz_cmp_ui(g,1)<=0 || mpz_cmp(g,n)>=0 || !mpz_divisible_p(n,g))) abort();
    gmp_fprintf(stderr,"EARLY\t%d\t%Zx\t%s\t%u\t",replace?early_mode:0,n,early_stage,early_curves);
    if (hit) gmp_fprintf(stderr,"%Zx\n",g); else fputs("-\n",stderr);
#endif
    return hit;
}
