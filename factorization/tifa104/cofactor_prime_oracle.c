/* Independent fully factored parity columns, used only by the verifier. */
#include <limits.h>
#include <stdio.h>
#include <flint/ulong_extras.h>

int main(void) {
    _Static_assert(sizeof(unsigned long)*CHAR_BIT == 64, "needs 64-bit word FLINT");
    unsigned long r;
    while (scanf("%lx", &r) == 1) {
        if (r < 2) return 1;
        n_factor_t f;
        n_factor_init(&f);
        n_factor(&f, r, 1);
        if (n_factor_evaluate(&f) != r) return 1;
        printf("%lx", r);
        for (int j = 0; j < f.num; j++) {
            if (!n_is_prime(f.p[j])) return 1;
            if (f.exp[j] & 1) printf(" %lx", f.p[j]);
        }
        putchar('\n');
    }
    return !feof(stdin);
}
