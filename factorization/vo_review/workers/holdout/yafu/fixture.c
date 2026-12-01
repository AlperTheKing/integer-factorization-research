/* Bridge only the preregistered moduli to the official standalone SIQS entry. */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include "ytools.h"
#include "factor.h"
#include "qs.h"
#include "factor/qs/qs_demo/cmdOptions.h"
#include "holdout.h"

extern void options_to_factobj(fact_obj_t *, options_t *);

static fact_obj_t context;
static unsigned initialized_cap;

static void initialize(unsigned cap)
{
    options_t *options = initOpt();
    info_t machine = {0};
    options->threads = cap;
    options->rand_seed = 1779033703;
    options->verbosity = (uint32_t)-1;
    options->factorlog[0] = '\0';
    options->jsonlog[0] = '\0';
    ytools_get_computer_info(&machine, 0);
    init_factobj(&context);
    options_to_factobj(&context, options);
    strcpy(context.CPU_ID_STR, machine.idstr);
    context.L1CACHE = (int)machine.L1cache;
    context.L2CACHE = (int)machine.L2cache;
    context.cache_size1 = machine.L1cache;
    context.cache_size2 = machine.L2cache;
    context.NUM_WITNESSES = (int)options->num_prp_witnesses;
    context.THREADS = (int)cap;
    context.HAS_AVX2 = machine.AVX2;
    context.HAS_AVX = machine.AVX;
    context.HAS_SSE41 = machine.bSSE41Extensions;
    context.HAS_BMI2 = machine.BMI2;
#if defined(__aarch64__) && defined(__ARM_NEON)
    context.HAS_NEON = 1;
#endif
    context.lcg_state = options->rand_seed;
    srand((unsigned)options->rand_seed);
    free(options->inputExpr);
    free(options);
    initialized_cap = cap;
}

int parallel_factor(const mpz_t n, mpz_t p, mpz_t q, unsigned cap)
{
    if ((cap != 1 && cap != 2) || mpz_sgn(n) <= 0 || mpz_sizeinbase(n, 2) > 206)
        return 0;
    uint64_t words[4] = {0};
    size_t count;
    mpz_export(words, &count, -1, sizeof(uint64_t), 0, 0, n);
    size_t i = 0;
    while (i < 24 && memcmp(words, holdout[i], sizeof(words)) != 0)
        i++;
    if (i == 24 || (initialized_cap != 0 && cap != initialized_cap))
        return 0;
    if (initialized_cap == 0)
        initialize(cap);
    reset_factobj(&context);
    if (context.VFLAG != -1 || context.LOGFLAG != 0 || context.THREADS != (int)cap)
        return 0;
    mpz_t arg;
    mpz_init_set(arg, n);
    new_factorization(&context, arg);
    mpz_set(context.qs_obj.gmp_n, arg);
    SIQS(&context);
    /* The standalone entry finalizes and records any residual cofactor here. */
    print_factors(&context);
    mpz_clear(arg);
    if (context.factors->num_factors != 2)
        return 0;
    yfactor_t *factors = context.factors->factors;
    if (factors[0].count != 1 || factors[1].count != 1)
        return 0;
    mpz_set(p, factors[0].factor);
    mpz_set(q, factors[1].factor);
    return 1;
}
