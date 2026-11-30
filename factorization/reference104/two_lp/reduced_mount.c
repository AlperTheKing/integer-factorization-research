#include <gmp.h>

/* Each self-contained mount requests one constant policy in the shared core. */
extern int reduced_factor(const mpz_t,mpz_t,mpz_t,unsigned,unsigned);

int parallel_factor(const mpz_t n,mpz_t p,mpz_t q,unsigned cap) {
    return reduced_factor(n,p,q,cap,REDUCED_MOUNT);
}
