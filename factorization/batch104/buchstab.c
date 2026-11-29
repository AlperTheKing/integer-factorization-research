/* Finite-size ECM target heuristic for composite residuals free of all
   primes <=65521. The numerical table depends only on their bit length. */
#include "experiment.h"

enum { GRID = 256, FIRST = 65, LAST = 104, END = (LAST * GRID / 16) - GRID };
static uint8_t median_bits[LAST - FIRST + 1];

void buchstab_init(void)
{
    double omega[END + 1], area[END + 1];
    double u_omega = 1;
    for (int k = GRID; k <= END; ++k) {
        double u = (double)k / GRID;
        if (k > 2 * GRID)
            u_omega += (omega[k - GRID - 1] + omega[k - GRID]) / (2 * GRID);
        omega[k] = u_omega / u;
        area[k] = k == GRID ? 0 : area[k - 1] + (omega[k - 1] + omega[k]) / (2 * GRID);
    }
    for (int b = FIRST; b <= LAST; ++b) {
        /* For s=log2(p), u=b/s-1. The model's measure in u is
           omega(u) du, with 1 <= u <= b/16-1. */
        double half = area[b * GRID / 16 - GRID] / 2;
        int k = GRID;
        while (area[k + 1] < half) ++k;
        double fraction = (half - area[k]) / (area[k + 1] - area[k]);
        double median = b / (1 + (k + fraction) / GRID);
        unsigned low = (unsigned)median;
        median_bits[b - FIRST] = (uint8_t)(low + (median > low));
    }
}

unsigned buchstab_target(unsigned bits)
{
    if (bits < FIRST || bits > LAST || !median_bits[bits - FIRST]) abort();
    return median_bits[bits - FIRST];
}
