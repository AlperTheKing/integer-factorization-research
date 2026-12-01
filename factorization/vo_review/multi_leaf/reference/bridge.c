/* The generated header contains only the 24 public fixture integers. */
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "fixtures.h"

#if defined(REF_VO)
#define main fixture_unused_cli
#include "vo_factor.c"
#undef main

static vo_ctx128_t *small;
static vo_ctx208_t *large;

int fixture_init(void) {
    vo_siqs128_global_init();
    vo_siqs208_global_init();
    small = vo_ctx128_create();
    large = vo_ctx208_create();
    return small && large;
}

void fixture_close(void) {
    vo_ctx128_destroy(small);
    vo_ctx208_destroy(large);
}

int fixture_call(unsigned idx, int partial, uint64_t out[4][4]) {
    if (idx >= FIXTURE_COUNT) return 0;
    u256 n;
    memcpy(n.w, fixtures[idx], sizeof n.w);
    if (partial) {
        u256 f = vo_siqs208_factor(large, n, NULL);
        memcpy(out[0], f.w, sizeof f.w);
        return 1;
    }
    u256 factors[MAX_FACTORS];
    int count = 0;
    if (!vo_factor_complete(small, large, n, factors, &count) || count <= 0 || count > 4)
        return 0;
    for (int i = 0; i < count; ++i)
        memcpy(out[i], factors[i].w, sizeof factors[i].w);
    return count;
}
#elif defined(REF_FLINT)
#include <flint/fmpz.h>
#include <flint/fmpz_factor.h>
_Static_assert(sizeof(ulong) == sizeof(uint64_t), "64-bit FLINT required");
int fixture_init(void) { flint_set_num_threads(1); return 1; }
void fixture_close(void) {}

int fixture_call(unsigned idx, int partial, uint64_t out[4][4]) {
    if (idx >= FIXTURE_COUNT || partial) return 0;
    ulong limbs[4];
    memcpy(limbs, fixtures[idx], sizeof limbs);
    fmpz_t n;
    fmpz_factor_t result;
    fmpz_init(n);
    fmpz_factor_init(result);
    fmpz_set_ui_array(n, limbs, 4);
    fmpz_factor(result, n);
    int count = 0;
    if (result->sign == 1 && result->num > 0 && result->num <= 4) {
        count = result->num;
        for (int i = 0; i < count; ++i) {
            if (result->exp[i] != 1) { count = 0; break; }
            fmpz_get_ui_array(limbs, 4, result->p + i);
            memcpy(out[i], limbs, sizeof limbs);
        }
    }
    fmpz_factor_clear(result);
    fmpz_clear(n);
    return count;
}
#else
#include <gmp.h>
#ifdef REF_TIFA
#include <tifa_factor.h>
#else
#define main fixture_unused_cli
#include "msiqs.c"
#undef main
#endif
int fixture_init(void) { return 1; }
void fixture_close(void) {}

static int copy_positive_list(mpz_t *values, size_t count, uint64_t out[4][4]) {
    if (count > 4 || count == 0) return 0;
    for (size_t i = 0; i < count; ++i) {
        if (mpz_cmp_ui(values[i],1) <= 0 || mpz_sizeinbase(values[i],2) > 256) return 0;
        memset(out[i], 0, 4*sizeof(uint64_t));
        mpz_export(out[i], NULL, -1, sizeof(uint64_t), 0, 0, values[i]);
    }
    return (int)count;
}

int fixture_call(unsigned idx, int partial, uint64_t out[4][4]) {
    if (idx >= FIXTURE_COUNT) return 0;
    mpz_t n;
    mpz_init(n);
    mpz_import(n, 4, -1, sizeof(uint64_t), 0, 0, fixtures[idx]);
    int count = 0;
#ifdef REF_TIFA
    tifa_options_t options = {0};
    options.hint = TIFA_FACTOR_RANDOM;
    options.threads = 1;
    mpz_array_t *values = alloc_mpz_array(8);
    uint32_array_t *mult = alloc_uint32_array(8);
    ecode_t status = tifa_factor(values, mult, n, FIND_COMPLETE_FACTORIZATION, &options);
    if (!partial && status == COMPLETE_FACTORIZATION_FOUND && values->length == mult->length) {
        count = copy_positive_list(values->data, values->length, out);
        for (int i = 0; i < count; ++i)
            if (mult->data[i] != 1) { count = 0; break; }
    }
    free_mpz_array(values);
    free_uint32_array(mult);
#else
    if (partial) {
        uint32_t length = 0;
        mpz_t *values = gmp_siqs(n, &length, 2, 0, 1, 0);
        count = copy_positive_list(values, length, out);
        gmp_siqs_free(values, length);
    } else {
        siqs_factor_list_t output = {NULL, 0, 0};
        int complete = collect_factors(n, &output, 1, NULL, 0);
        if (complete) {
            sort_factors(&output);
            count = copy_positive_list(output.values, output.count, out);
        }
        for (size_t i = 0; i < output.count; ++i) mpz_clear(output.values[i]);
        free(output.values);
    }
#endif
    mpz_clear(n);
    return count;
}
#endif
