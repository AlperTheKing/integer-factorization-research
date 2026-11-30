/* Called only by the owning SIQS context, before any worker receives a copy. */
#include <gmp.h>
#include <limits.h>
#include <stdint.h>
#include <stdlib.h>

extern size_t tifa_pack_product_words(const uint32_t *, size_t, unsigned long *, size_t);

static void multiply_words(mpz_ptr out, const unsigned long *words, size_t count)
{
    if (count <= 16) {
        mpz_set_ui(out, count == 0 ? 1 : words[0]);
        for (size_t i=1; i<count; ++i) mpz_mul_ui(out, out, words[i]);
        return;
    }
    size_t middle = count / 2;
    mpz_t right;
    mpz_init(right);
    multiply_words(out, words, middle);
    multiply_words(right, words + middle, count - middle);
    mpz_mul(out, out, right);
    mpz_clear(right);
}

void tifa_init_factor_base_product(mpz_ptr out, const uint32_t *base, size_t length)
{
    /* On a 64-bit unsigned long any two uint32_t factors fit together.
       The last group alone can have only one factor. */
    size_t capacity = ULONG_MAX >= UINT64_MAX ? length/2 + length%2 : length;
    unsigned long local[128];
    unsigned long *words = local;
    if (capacity > sizeof(local)/sizeof(*local)) {
        if (capacity > SIZE_MAX/sizeof(*words)) abort();
        words = malloc(capacity*sizeof(*words));
        if (words == NULL) abort();
    }
    size_t count = tifa_pack_product_words(base, length, words, capacity);
    if (count > capacity) abort();
    mpz_init(out);
    multiply_words(out, words, count);
    if (words != local) free(words);
}
