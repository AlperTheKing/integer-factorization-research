/* Product/remainder tree for distinct positive 64-bit residuals on LP64. */
#include <gmp.h>
#include <limits.h>
#include <stdint.h>
#include <stdlib.h>

_Static_assert(ULONG_MAX == UINT64_MAX, "requires GMP unsigned-long functions on LP64");

int cofactor_batch_gcd(const uint64_t *values, uint64_t *gcds, size_t n)
{
    if (n == 0) return 0;
    size_t leaves = 1;
    while (leaves < n) {
        if (leaves > SIZE_MAX / 2) return -1;
        leaves *= 2;
    }
    if (leaves > SIZE_MAX / (2 * sizeof(mpz_t))) return -1;
    mpz_t *tree = malloc(2 * leaves * sizeof(*tree));
    if (!tree) return -1;
    for (size_t i = 1; i < 2 * leaves; ++i) mpz_init(tree[i]);
    for (size_t i = 0; i < leaves; ++i)
        mpz_set_ui(tree[leaves + i], i < n ? values[i] : 1);
    for (size_t i = leaves; --i > 0;)
        mpz_mul(tree[i], tree[2*i], tree[2*i + 1]);

    /* Overwrite each node product H by P mod H². For a child H of T,
       H² divides T², so the already reduced parent is sufficient. */
    mpz_t tmp;
    mpz_init(tmp);
    for (size_t i = 1; i < leaves; ++i) {
        for (size_t child = 2*i; child <= 2*i + 1; ++child) {
            mpz_mul(tmp, tree[child], tree[child]);
            mpz_mod(tree[child], tree[i], tmp);
        }
    }
    for (size_t i = 0; i < n; ++i) {
        mpz_divexact_ui(tmp, tree[leaves+i], values[i]);
        gcds[i] = mpz_gcd_ui(NULL, tmp, values[i]);
    }
    mpz_clear(tmp);
    for (size_t i = 1; i < 2 * leaves; ++i) mpz_clear(tree[i]);
    free(tree);
    return 0;
}
