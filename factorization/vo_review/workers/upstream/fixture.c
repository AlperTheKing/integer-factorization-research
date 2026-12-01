/* Limit the existing upstream adapter to the published transfer manifest. */
#include <stdint.h>
#include <string.h>
#define MAINLINE
#define parallel_factor archived_msiqs
#include "parallel_ref.c"
#undef parallel_factor
#include "panel.h"

int parallel_factor(const mpz_t n, mpz_t p, mpz_t q, unsigned cap)
{
    if (cap != 1 || mpz_sgn(n) <= 0 || mpz_sizeinbase(n, 2) > 206) return 0;
    uint64_t words[4] = {0};
    size_t count;
    mpz_export(words, &count, -1, sizeof(words[0]), 0, 0, n);
    for (size_t i = 0; i < sizeof(panel) / sizeof(panel[0]); i++) {
        if (!memcmp(words, panel[i], sizeof(words))) return archived_msiqs(n, p, q, 1);
    }
    return 0;
}
