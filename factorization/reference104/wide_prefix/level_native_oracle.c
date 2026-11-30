/* Independent QA invokes the pristine public Montgomery single-curve primitive.
 * Its small local table deliberately uses explicit specifications for the nine
 * levels, with no access to production schedule metadata or thread state. */
#include "mont_ecm.h"
#include <gmp.h>
int curve_oracle(mpz_ptr factor,mpz_srcptr n,unsigned id,unsigned k) {
    static const unsigned b[9]={50,100,200,400,800,1600,3200,6400,12800};
    static mont_ecm_plan_t *plan[9];
    if (id>=9) return -1;
    if (!plan[id]) plan[id]=alloc_mont_ecm_plan(b[id],50*b[id]);
    return mont_ecm_nth_curve(factor,n,k,plan[id]) ? 1 : 0;
}
