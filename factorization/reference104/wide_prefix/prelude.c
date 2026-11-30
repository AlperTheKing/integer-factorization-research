/* Narrow resident interface for generated odd products in the 132–192 bit study. */
#include <stdint.h>
#include <gmp.h>
#include "tifa_factor.h"
#include "tuning.h"
#include <pthread.h>

_Thread_local uint32_t prelude_max_curves = UINT32_MAX;
_Thread_local unsigned prelude_hit_stage = 0;
static pthread_once_t prelude_tuning_once = PTHREAD_ONCE_INIT;
static void prelude_use_factory_tuning(void) { tifa_tuning_set_dir(""); }

int prelude_factor(mpz_srcptr n, mpz_ptr p, mpz_ptr q, unsigned workers,
                   unsigned max_curves, unsigned *stage) {
    if (stage) *stage=0;
    if (!n || !p || !q || mpz_sgn(n)<=0 || mpz_even_p(n) ||
        mpz_sizeinbase(n,2)<132 || mpz_sizeinbase(n,2)>192 ||
        (workers!=1 && workers!=2) || p==q || p==n || q==n) return -1;
    pthread_once(&prelude_tuning_once,prelude_use_factory_tuning);
    prelude_max_curves=max_curves;
    prelude_hit_stage=0;
    tifa_options_t options = {.threads=workers,.hint=TIFA_FACTOR_RANDOM};
    mpz_array_t *found=alloc_mpz_array(4);
    ecode_t status=tifa_factor(found,NULL,n,FIND_SOME_FACTORS,&options);
    int result=0;
    if (status==SOME_FACTORS_FOUND || status==COMPLETE_FACTORIZATION_FOUND) {
        result=-1;
        for (unsigned i=0;i<found->length;i++) {
            mpz_srcptr g=found->data[i];
            if (mpz_cmp_ui(g,1)<=0 || mpz_cmp(g,n)>=0 || !mpz_divisible_p(n,g)) continue;
            mpz_set(p,g);
            mpz_divexact(q,n,p);
            if (mpz_cmp(p,q)>0) mpz_swap(p,q);
            if (stage) *stage=prelude_hit_stage ? prelude_hit_stage : 1;
            result=1;
            break;
        }
    } else if (status!=NO_FACTOR_FOUND) {
        result=-1;
    }
    free_mpz_array(found);
    prelude_max_curves=UINT32_MAX;
    prelude_hit_stage=0;
    if (result!=1) { mpz_set_ui(p,0); mpz_set_ui(q,0); }
    return result;
}
