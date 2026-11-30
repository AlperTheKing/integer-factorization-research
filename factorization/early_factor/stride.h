// Included after TIFA's common add_found(), before the final SIQS call.
#include <stdlib.h>
#include <string.h>
_Static_assert(sizeof(mp_limb_t)==sizeof(unsigned long),"GMP limb ABI");
_Static_assert(sizeof(__mpz_struct)==2*sizeof(int)+sizeof(void *),"GMP integer ABI");
extern void *stride_setup(void);
extern void stride_clear(void *);
extern bool stride_factor(const void *,mpz_srcptr,unsigned,mpz_ptr);
static void *stride_context;
static unsigned stride_mode;
static void stride_finish(void) {stride_clear(stride_context);}
void configure_stride(void) {
    const char *s=getenv("FACTOR_STRIDE");
    if (!s || strcmp(s,"off")==0) return;
    if (strcmp(s,"usual")==0) stride_mode=1;
    else if (strcmp(s,"operand")==0) stride_mode=2;
    else if (strcmp(s,"width")==0) stride_mode=3;
    else exit(2);
    stride_context=stride_setup();
    if (!stride_context || atexit(stride_finish)) abort();
}
static bool try_stride(mpz_array_t *factors, uint32_array_t *multis,
                       const mpz_t n, factoring_mode_t mode) {
    mpz_t d;
    mpz_init(d);
    bool found=stride_factor(stride_context,n,stride_mode,d);
#ifdef STRIDE_TRACE
    gmp_fprintf(stderr,"STRIDE\t%Zx\t%u\t%Zd\n",n,found,(found?d:n));
#endif
    if (!found){mpz_clear(d);return false;}
    if (mpz_cmp_ui(d,1)<=0 || mpz_cmp(d,n)>=0 || !mpz_divisible_p(n,d)) abort();
    mpz_array_t *parts=alloc_mpz_array(2);
    append_mpz_to_array(parts,d);
    mpz_divexact(d,n,d);
    append_mpz_to_array(parts,d);
    mpz_clear(d);
    uint32_t nf=factors->length, nm=multis?multis->length:0;
    ecode_t result=add_found(factors,multis,parts,n,mode);
    free_mpz_array(parts);
    if (result==(ecode_t)mode_to_outcome[mode])return true;
    factors->length=nf;
    if (multis)multis->length=nm;
    return false;
}
