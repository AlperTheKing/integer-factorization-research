/* Retrospective rank oracle. Input is count, native-base primorial (hex),
   then that many positive polynomial norms (hex) in physical order. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <gmp.h>
#include <flint/fmpz.h>
#include <flint/fmpz_factor.h>

enum { BLOCK = 32 };

/* Remove every valuation at primes dividing support. */
static void strip(mpz_t value, const mpz_t support, mpz_t scratch)
{
    for (;;) {
        mpz_gcd(scratch, value, support);
        if (mpz_cmp_ui(scratch, 1) == 0) return;
        mpz_divexact(value, value, scratch);
    }
}

int main(void)
{
    size_t count, leaves = 1;
    if (scanf("%zu", &count) != 1 || !count || count > SIZE_MAX / sizeof(mpz_t))
        return 1;
    size_t blocks = (count - 1) / BLOCK + 1;
    while (leaves < blocks) leaves *= 2;
    mpz_t *values = calloc(count, sizeof(*values));
    mpz_t *tree = calloc(2 * leaves, sizeof(*tree));
    if (!values || !tree) return 1;
    mpz_t base, square, tmp, shared, private, rough, prime;
    mpz_inits(base, square, tmp, shared, private, rough, prime, NULL);
    if (!mpz_inp_str(base, stdin, 16) || mpz_sgn(base) <= 0) return 1;
    for (size_t i = 1; i < 2 * leaves; i++) mpz_init_set_ui(tree[i], 1);
    for (size_t i = 0; i < count; i++) {
        mpz_init(values[i]);
        if (!mpz_inp_str(values[i], stdin, 16) || mpz_sgn(values[i]) <= 0) return 1;
        mpz_ptr leaf = tree[leaves + i / BLOCK];
        mpz_mul(leaf, leaf, values[i]);
    }
    for (size_t i = leaves; --i > 0;) mpz_mul(tree[i], tree[2*i], tree[2*i+1]);
    mpz_mul(tree[1], tree[1], base);
    for (size_t i = 1; i < leaves; i++) {
        for (size_t child = 2*i; child <= 2*i+1; child++) {
            mpz_mul(square, tree[child], tree[child]);
            mpz_mod(tree[child], tree[i], square);
        }
        mpz_clear(tree[i]);
    }

    fmpz_t value, factor, check;
    fmpz_init(value);
    fmpz_init(factor);
    fmpz_init(check);
    fmpz_factor_t decomposition;
    fmpz_factor_init(decomposition);
    for (size_t i = 0; i < count; i++) {
        mpz_mul(square, values[i], values[i]);
        mpz_mod(tmp, tree[leaves + i / BLOCK], square);
        mpz_divexact(tmp, tmp, values[i]);
        mpz_gcd(shared, tmp, values[i]);
        mpz_set(private, values[i]);
        strip(private, shared, tmp);
        if (mpz_perfect_square_p(private)) {
            mpz_set(rough, values[i]);
            strip(rough, base, tmp);
            gmp_printf("%zu %Zx", i, rough);
            /* private is coprime to the native base and has even valuations. */
            mpz_divexact(tmp, rough, private);
            fmpz_set_mpz(value, tmp);
            fmpz_factor(decomposition, value);
            fmpz_factor_expand(check, decomposition);
            if (!fmpz_equal(check, value)) return 2;
            for (slong j = 0; j < decomposition->num; j++) {
                fmpz_factor_get_fmpz(factor, decomposition, j);
                if (!fmpz_is_prime(factor)) return 2;
                if (decomposition->exp[j] & 1) {
                    fmpz_get_mpz(prime, factor);
                    gmp_printf(" %Zx", prime);
                }
            }
            putchar('\n');
        }
        mpz_clear(values[i]);
    }
    for (size_t i = leaves; i < 2 * leaves; i++) mpz_clear(tree[i]);
    free(tree);
    free(values);
    fmpz_factor_clear(decomposition);
    fmpz_clear(value);
    fmpz_clear(factor);
    fmpz_clear(check);
    mpz_clears(base, square, tmp, shared, private, rough, prime, NULL);
    return ferror(stdout) ? 1 : 0;
}
