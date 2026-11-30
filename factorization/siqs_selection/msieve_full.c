// Adapter for the complete stock Msieve partition in the common A4 service.
#include "driver.h"
#include "msieve.h"
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

unsigned uniform_tifa_calls, uniform_pari_fallbacks;

void uniform_tifa_setup(void) {}

long uniform_tifa_factor(struct entry **out, mpz_srcptr n, unsigned long scale)
{
    *out = NULL;
    if (scale != 1 || mpz_cmp_ui(n, 1) < 0) abort();
    if (mpz_cmp_ui(n, 1) == 0) return 0;
    ++uniform_tifa_calls;  // The shared driver calls this field the backend call count.
    const char *scratch = getenv("TMPDIR");
    char save[PATH_MAX], logfile[PATH_MAX], fb[PATH_MAX];
    if (!scratch ||
        snprintf(save,sizeof(save),"%s/msieve.dat",scratch) >= (int)sizeof(save) ||
        snprintf(logfile,sizeof(logfile),"%s/msieve.log",scratch) >= (int)sizeof(logfile) ||
        snprintf(fb,sizeof(fb),"%s/msieve.fb",scratch) >= (int)sizeof(fb)) abort();
    char *number = mpz_get_str(NULL,10,n);
    uint32 l1, l2;
    get_cache_sizes(&l1,&l2);
    msieve_obj *job = msieve_obj_new(number,0,save,logfile,fb,
        1+(uint32)mpz_fdiv_ui(n,4294967291UL),1+(uint32)mpz_fdiv_ui(n,4294967279UL),
        0,get_cpu_type(),l1,l2,1,0,NULL);
    if (!job) abort();
    msieve_run(job);
    size_t count=0;
    for (msieve_factor *f=job->factors; f; f=f->next) ++count;
    if (count>mpz_sizeinbase(n,2) || count>LONG_MAX) abort();
    struct entry *part=calloc(count, sizeof(*part));
    if (count && !part) abort();
    mpz_t rem;
    mpz_init_set(rem,n);
    size_t used=0;
    int complete=(job->flags & MSIEVE_FLAG_FACTORIZATION_DONE) != 0;
    for (msieve_factor *f=job->factors; f && complete; f=f->next) {
        if (f->factor_type==MSIEVE_COMPOSITE) { complete=0; break; }
        mpz_init(part[used].p);
        part[used].e=1;
        if (mpz_set_str(part[used].p,f->number,10) ||
            mpz_cmp_ui(part[used].p,1)<=0 || !mpz_divisible_p(rem,part[used].p)) abort();
        mpz_divexact(rem,rem,part[used].p);
        ++used;
    }
    complete=complete && mpz_cmp_ui(rem,1)==0;
    mpz_clear(rem);
    msieve_obj_free(job);
    void (*release)(void *,size_t);
    mp_get_memory_functions(NULL,NULL,&release);
    release(number,strlen(number)+1);
    if (complete) {
        *out=part;
        return (long)used;
    }
    for (size_t i=0; i<used; ++i) mpz_clear(part[i].p);
    free(part);
    ++uniform_pari_fallbacks;
    long len=pp_pari_factor(out,n);
    if (len<=0) abort();
    return len;
}
