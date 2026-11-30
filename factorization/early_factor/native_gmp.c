/* One initialized curve parameter block for all levels of one cofactor. */
#include <ecm.h>
#include <stdint.h>
#include <stdlib.h>

int early_gmp_levels(mpz_ptr out, mpz_srcptr n, const uint32_t *bounds,
                     const uint32_t *counts, uint32_t levels,
                     int (*stop)(void), uint32_t *tried)
{
    if (!levels) return 0;
    mpz_t input;
    mpz_init_set(input, n); /* public libecm ABI takes writable n */
    ecm_params params;
    ecm_init(params);
    params->param = ECM_PARAM_SUYAMA;
    params->stop_asap = stop;
    int result = 0;
    for (uint32_t i = 0; i < levels && !result; ++i) {
        for (uint32_t j = 0; j < counts[i]; ++j) {
            if (stop()) goto done;
            ecm_reset(params);
            mpz_set_ui(params->sigma, 6U + *tried);
            mpz_set_ui(params->B2, 50UL * bounds[i]);
            ++*tried;
            const int rc = ecm_factor(out, input, bounds[i], params);
            if (rc < 0) { result = -1; break; }
            if (rc > 0 && mpz_cmp_ui(out, 1) > 0 && mpz_cmp(out,n) < 0) {
                if (!mpz_divisible_p(n,out)) abort();
                result = 1;
                break;
            }
        }
    }
done:
    ecm_clear(params);
    mpz_clear(input);
    return result;
}
