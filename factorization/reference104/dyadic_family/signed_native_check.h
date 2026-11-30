#include <pthread.h>
static pthread_mutex_t signed_native_mutex=PTHREAD_MUTEX_INITIALIZER;
static void signed_native_verify(siqs_poly_t* poly) {
    unsigned roots=0;
    mpz_t rhs;
    mpz_init(rhs);
    mpz_mul(rhs,poly->b,poly->b);
    mpz_submul(rhs,poly->a,poly->c);
    if (mpz_cmp(rhs,poly->n)) abort();
    mpz_clear(rhs);
    if (poly->q2 && mpz_even_p(poly->b)) abort();
    for (unsigned i=1;i<poly->factor_base->length;++i) {
        uint32_t p=poly->factor_base->data[i];
        uint64_t m=mpz_fdiv_ui(poly->a,p), b=mpz_fdiv_ui(poly->b,p);
        uint64_t d=mpz_fdiv_ui(poly->n,p);
        if (poly->sqrtm_pi->data[i]*(uint64_t)poly->sqrtm_pi->data[i]%p!=d) abort();
        if (!m) continue;
        if (poly->q2) m*=2;
        int32_t r[2]={poly->sol1->data[i],poly->sol2->data[i]};
        for (unsigned j=0;j<2;++j) {
            if (r[j]<0 || (uint32_t)r[j]>=p) abort();
            uint64_t u=(m*(uint64_t)r[j]+b)%p;
            if (u*u%p!=d) abort();
        }
        roots+=2;
    }
    if (getenv("SIGNED_NATIVE_TRACE")) {
        pthread_mutex_lock(&signed_native_mutex);
        gmp_fprintf(stderr,"P %Zx %Zx %Zx %u\n",poly->n,poly->a,poly->b,roots);
        pthread_mutex_unlock(&signed_native_mutex);
    }
}
