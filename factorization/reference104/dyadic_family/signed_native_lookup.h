
/* Diagnostic API. Positive/negative return values are signed KS multipliers. */
__attribute__((visibility("default")))
int signed_native_choice(const char *hex) {
    mpz_t n;
    if (mpz_init_set_str(n,hex,16) != 0) { mpz_clear(n); return 0; }
    if (mpz_sgn(n) <= 0 || mpz_even_p(n)) { mpz_clear(n); return 0; }
    size_t bits=mpz_sizeinbase(n,2);
    tifa_tuning_set_dir(bits>=72 && bits<=104 ? NULL : "");
    siqs_params_t settings;
    set_siqs_params_to_default(n,&settings);
    uint32_t res[KS_NPRIMES], magnitude, known;
    int8_t legendre[KS_NPRIMES];
    int sign=signed_native_pick(n,settings.nprimes_in_base,&magnitude,res,legendre,&known);
    mpz_clear(n);
    return sign * (int)magnitude;
}
