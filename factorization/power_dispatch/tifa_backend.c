/* Full stock TIFA 0.5.2, with PARI on any unresolved output component. */
#include "driver.h"
#include "tifa_factor.h"
#include "tuning.h"
#include <limits.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

unsigned uniform_tifa_calls, uniform_pari_fallbacks;

static void invalid(const char *message)
{
    fprintf(stderr, "TIFA completion: %s\n", message);
    exit(2);
}

void uniform_tifa_setup(void) { tifa_tuning_set_dir(""); }

static void append(struct entry **out, long *length, struct entry *part, long count,
                   unsigned long scale)
{
    if (count < 0 || *length > LONG_MAX - count || (size_t)(*length+count) > SIZE_MAX/sizeof(**out))
        invalid("factor count");
    if (count) {
        struct entry *all = realloc(*out, (size_t)(*length+count)*sizeof(**out));
        if (!all) invalid("allocation");
        *out = all;
        for (long i = 0; i < count; ++i) {
            if (!part[i].e || part[i].e > ULONG_MAX/scale) invalid("exponent overflow");
            part[i].e *= scale;
        }
        memcpy(all+*length, part, (size_t)count*sizeof(*part));
        *length += count;
    }
    free(part);
}

static void append_prime(struct entry **out, long *len, mpz_srcptr p, unsigned long exponent)
{
    struct entry *one = malloc(sizeof(*one));
    if (!one) invalid("prime entry allocation");
    mpz_init_set(one->p, p);
    one->e = exponent;
    append(out, len, one, 1, 1);
}

static void finish_part(struct entry **out, long *len, mpz_srcptr x, unsigned long scale)
{
    if (mpz_cmp_ui(x,1) == 0) return;
    if (mpz_probab_prime_p(x,25)) {
        append_prime(out,len,x,scale);
        return;
    }
    struct entry *extra = NULL;
    ++uniform_pari_fallbacks;
    long n = pp_pari_factor(&extra,x);
    if (n < 1) invalid("incomplete PARI fallback");
    append(out,len,extra,n,scale);
}

long uniform_tifa_factor(struct entry **out, mpz_srcptr n, unsigned long scale)
{
    if (mpz_sgn(n) <= 0 || !scale) invalid("input/scale");
    *out = NULL;
    if (mpz_cmp_ui(n,1) == 0) return 0;
    const tifa_options_t options = {.threads=1, .hint=TIFA_FACTOR_RANDOM};
    mpz_array_t *fac = alloc_mpz_array(8);
    uint32_array_t *mult = alloc_uint32_array(8);
    ++uniform_tifa_calls;
    ecode_t code = tifa_factor(fac,mult,n,FIND_COMPLETE_FACTORIZATION,&options);
    if (fac->length != mult->length) invalid("unpaired multiplicities");
    long count = 0;
    mpz_t rem, power;
    mpz_init_set(rem,n);
    mpz_init(power);
    for (uint32_t i=0; i<fac->length; ++i) {
        unsigned long e=mult->data[i];
        if (!e || e > ULONG_MAX/scale || mpz_cmp_ui(fac->data[i],1)<=0)
            invalid("invalid factor");
        if (code == COMPLETE_FACTORIZATION_FOUND) {
            append_prime(out,&count,fac->data[i],e*scale);
        } else {
            mpz_pow_ui(power,fac->data[i],e);
            if (!mpz_divisible_p(rem,power)) invalid("invalid partial run");
            mpz_divexact(rem,rem,power);
            finish_part(out,&count,fac->data[i],e*scale);
        }
    }
    if (code == COMPLETE_FACTORIZATION_FOUND) {
        if (!count) invalid("empty complete result");
    } else {
        finish_part(out,&count,rem,scale);
    }
    mpz_clears(rem,power,NULL);
    free_mpz_array(fac);
    free_uint32_array(mult);
    return count;
}
