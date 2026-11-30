/* Include the pinned A4 implementation to call its original decision entry points. */
#include "a4v2.c"
#define EXPORT __attribute__((visibility("default")))

EXPORT int a4pair_mpz(mpz_srcptr n)
{
    a4_result_t result;
    switch (a4_decide(n, 128, &result)) {
    case A4_COMPOSITE: return 0;
    case A4_PRIME: return 1;
    case A4_PROBABLE: return 2;
    default: return -1;
    }
}

static int tiny_verdict(mpz_srcptr n)
{
    if (mpz_cmp_ui(n, 2) < 0) return 0;
    if (mpz_cmp_ui(n, 200) <= 0) {
        unsigned long small = mpz_get_ui(n);
        for (unsigned long d = 2; d * d <= small; ++d)
            if (small % d == 0) return 0;
        return 1;
    }
    return mpz_even_p(n) ? 0 : -1;
}

EXPORT int mrpair_mpz(mpz_srcptr n)
{
    int small = tiny_verdict(n);
    if (small >= 0) return small;
    return mr_rounds(n, 64, NULL, NULL, NULL) ? 2 : 0;
}

EXPORT int sqftpair_mpz(mpz_srcptr n)
{
    int small = tiny_verdict(n);
    if (small >= 0) return small;
    return sqft3_os(n, sqft3_rounds(128), NULL, NULL, NULL) ? 2 : 0;
}

static int from_words(uint64_t hi, uint64_t lo, int (*decide)(mpz_srcptr))
{
    uint64_t words[2] = {lo, hi};
    mpz_t n;
    mpz_init(n);
    mpz_import(n, hi ? 2 : 1, -1, sizeof(*words), 0, 0, words);
    int verdict = decide(n);
    mpz_clear(n);
    return verdict;
}

EXPORT int a4pair_verdict(uint64_t hi, uint64_t lo) { return from_words(hi, lo, a4pair_mpz); }
EXPORT int mrpair_verdict(uint64_t hi, uint64_t lo) { return from_words(hi, lo, mrpair_mpz); }
EXPORT int sqftpair_verdict(uint64_t hi, uint64_t lo) { return from_words(hi, lo, sqftpair_mpz); }
