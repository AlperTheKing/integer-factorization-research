/* Replay the pinned native tuner's SIQS sampling loop for disjointness checks. */
#include "tune_numgen.h"
#include <stdio.h>

int main(void)
{
    gmp_randstate_t rng;
    gmp_randinit_default(rng);
    gmp_randseed_ui(rng, 111019);
    mpz_t n, p, q;
    mpz_inits(n, p, q, NULL);
    puts("bits\tn_hex\tp_hex\tq_hex");
    for (unsigned bits = 72; bits <= 104; bits += 4) {
        unsigned trials = bits < 90 ? 50 : 25;
        for (unsigned i = 0; i < trials; i++) {
            tune_gen_composite(n, p, 2, bits, rng);
            mpz_divexact(q, n, p);
            gmp_printf("%u\t%Zx\t%Zx\t%Zx\n", bits, n, p, q);
        }
    }
    mpz_clears(n, p, q, NULL);
    gmp_randclear(rng);
    return ferror(stdout) != 0;
}
