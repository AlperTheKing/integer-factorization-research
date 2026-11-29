#include "factor24.h"

#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    /* Independent Eratosthenes sieve. Product, primality and ordering suffice
       to verify the complete output for each input by unique factorization. */
    unsigned char *composite = calloc(F24_LIMIT, 1);
    if (!composite) return 1;
    composite[0] = composite[1] = 1;
    for (uint32_t p = 2; p * p < F24_LIMIT; ++p)
        if (!composite[p])
            for (uint32_t m = p * p; m < F24_LIMIT; m += p) composite[m] = 1;
    for (int m = 0; m < F24_COUNT; ++m) {
        f24_init(m);
        for (uint32_t n = 1; n < F24_LIMIT; ++n) {
            uint32_t out[24];
            unsigned count = 0;
            f24_run(m, n, out, &count);
            uint32_t left = n;
            for (unsigned i = 0; i < count; ++i) {
                uint32_t p = out[i];
                if (p >= F24_LIMIT || composite[p] || (i && p < out[i-1]) || left % p)
                    goto bad;
                left /= p;
            }
            if (left == 1) continue;
        bad:
            fprintf(stderr, "%s failed for %" PRIu32 "\n", f24_names[m], n);
            return 1;
        }
        printf("%s verified for 1..%" PRIu32 "\n", f24_names[m], F24_LIMIT - 1);
    }
    free(composite);
    return 0;
}
