#include <pthread.h>
static pthread_mutex_t dyadic_trace_mutex = PTHREAD_MUTEX_INITIALIZER;

static void dyadic_verify(siqs_poly_t *poly)
{
    unsigned e = poly->q2 ? dyadic_level(poly->n) : 0;
    if (e < 2) return;
    unsigned mask = (1U << (e+1)) - 1;
    unsigned b = mpz_fdiv_ui(poly->b, mask+1);
    if ((b & 3U) != 1 || (b*b & mask) != mpz_fdiv_ui(poly->n,mask+1)) abort();
    unsigned root_checks=0;
    for (unsigned i=1; i<poly->factor_base->length; ++i) {
        uint32_t p=poly->factor_base->data[i];
        unsigned long slope=mpz_fdiv_ui(poly->a,p);
        if (!slope) continue;
        unsigned long shift=mpz_fdiv_ui(poly->b,p);
        unsigned long disc=mpz_fdiv_ui(poly->n,p);
        int32_t r[2]={poly->sol1->data[i],poly->sol2->data[i]};
        root_checks += 2;
        for (unsigned j=0; j<2; ++j) {
            if (r[j]<0 || (uint32_t)r[j]>=p) abort();
            unsigned long u=(((slope<<e)%p)*(unsigned long)r[j]+shift)%p;
            if ((u*u)%p!=disc) abort();
        }
    }
    if (getenv("DYADIC_TRACE")) {
        pthread_mutex_lock(&dyadic_trace_mutex);
        gmp_fprintf(stderr,"D %Zx %u %Zx %Zx %u\n",poly->n,e,poly->a,poly->b,root_checks);
        pthread_mutex_unlock(&dyadic_trace_mutex);
    }
}
