/* Included by the matched, semiprime-only bridge after its valid_pair routine. */
static int qs_word(const fmpz *value, unsigned long *word)
{
    if (fmpz_sgn(value) <= 0 || !fmpz_abs_fits_ui(value)) return 0;
    *word = fmpz_get_ui(value);
    return 1;
}

/* Return 0 for two native prime factors, 1 for an exact-division completion,
   and 2 if the caller must switch to the complete factorizer on the input. */
static int complete_qs_result(wide n, const fmpz_factor_t factors,
                              unsigned long *p, unsigned long *q)
{
    if (factors->sign == 1 && factors->num == 2 &&
        factors->exp[0] == 1 && factors->exp[1] == 1 &&
        qs_word(factors->p, p) && qs_word(factors->p+1, q) &&
        valid_pair(n, *p, *q)) return 0;

    for (slong i = 0; i < factors->num; ++i) {
        unsigned long d;
        if (!qs_word(factors->p+i, &d) || d <= 1 || d >= n || n % d) continue;
        wide c = n/d;
        if (c <= ULONG_MAX && valid_pair(n, d, (unsigned long)c)) {
            *p = d;
            *q = (unsigned long)c;
            return 1;
        }
    }
    return 2;
}
