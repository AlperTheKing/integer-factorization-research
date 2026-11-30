#ifndef ASAL_ORIENTED_H
#define ASAL_ORIENTED_H

#include <gmp.h>
#include <stdint.h>
#include <stdlib.h>
#include "bernsteinisms.h"

int32_t oriented_pair(mpz_ptr, mpz_srcptr, mpz_srcptr, mpz_srcptr, uint32_t);
uint32_t oriented_bern_siqs(const mpz_t, lp_table_t*, mpz_array_t*, mpz_array_t*,
                            uint32_array_t*, const mpz_array_t*, const mpz_array_t*,
                            const uint32_array_t*, const mpz_array_t*, const mpz_t,
                            mpz_srcptr, int32_t*);

enum oriented_event {
    OR_MATCH, OR_DUPLICATE, OR_PLUS, OR_MINUS, OR_FALLBACK, OR_NONUNIT,
    OR_STOCK, OR_RESTORE, OR_EVENTS
};

#ifdef ORIENTED_CHECK
extern _Thread_local uint64_t oriented_events[OR_EVENTS];
#define OR_COUNT(event) (++oriented_events[(event)])
#else
#define OR_COUNT(event) ((void)0)
#endif

// The existing deduplicator compares absolute, unreduced integers. Rebuild
// its exact original key, Z * inv(r,N), before the first deduplicating pass.
static inline void oriented_restore(mpz_ptr w, int32_t mark, mpz_srcptr d,
                                    mpz_srcptr n, mpz_ptr inverse) {
    unsigned long r = (unsigned long)(mark < 0 ? -mark : mark);
    mpz_mul_ui(w, w, r);
    if (mark > 0) mpz_add(w, w, d);
    else mpz_sub(w, w, d);
    mpz_set_ui(inverse, r);
    if (!mpz_invert(inverse, inverse, n)) abort();
    mpz_mul(w, w, inverse);
}

#ifdef ORIENTED_CHECK
static inline void oriented_reference(mpz_srcptr w, int32_t mark, mpz_srcptr u,
                                      mpz_srcptr v, mpz_srcptr d, mpz_srcptr n) {
    unsigned long r = (unsigned long)(mark < 0 ? -mark : mark);
    mpz_t original, restored, inverse, t, norm, rhs;
    mpz_inits(original, restored, inverse, t, norm, rhs, NULL);
    mpz_set_ui(inverse, r);
    if (!mpz_invert(inverse, inverse, n)) abort();
    mpz_mul(original,u,v);
    mpz_mul(original,original,inverse);
    mpz_sub(t,original,w);
    if (!mpz_divisible_p(t,n)) abort();
    mpz_set(restored,w);
    oriented_restore(restored,mark,d,n,inverse);
    if (mpz_cmp(restored,original)) abort();
    if (mark > 0) mpz_sub(t,u,v);
    else mpz_add(t,u,v);
    if (!mpz_divisible_ui_p(t,r)) abort();
    mpz_divexact_ui(t,t,r);
    mpz_mul(t,t,t);
    mpz_mul(norm,w,w);
    mpz_submul(norm,d,t);
    mpz_mul(rhs,u,u);
    mpz_sub(rhs,rhs,d);
    mpz_mul(t,v,v);
    mpz_sub(t,t,d);
    mpz_mul(rhs,rhs,t);
    mpz_mul_ui(norm,norm,r);
    mpz_mul_ui(norm,norm,r);
    if (mpz_cmp(norm,rhs)) abort();
    mpz_clears(original,restored,inverse,t,norm,rhs,NULL);
}
#endif
#endif
