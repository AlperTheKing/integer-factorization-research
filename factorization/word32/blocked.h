/* Included by the uint32 pilot with -DWORD32_BLOCKED. Reuses its tables. */

enum { FRONT_BEGIN = 3, FRONT_END = 35, FRONT_BLOCK = 8 };

/* The whole mask is valid after removing any subset of its hits: distinct
   primes are coprime. The mask stores divisibility, not the old quotient.
   remove_prime computes the quotient and multiplicity from the live value. */
static uint32_t strip_front_block(n_factor_t *out, uint32_t n, size_t i)
{
    unsigned mask = 0;
    for (unsigned j = 0; j < FRONT_BLOCK; ++j)
        mask |= (unsigned)(n * inverses[i + j] <= quotient_limits[i + j]) << j;
    while (mask) {
        unsigned bit = (unsigned)__builtin_ctz(mask);
        n = remove_prime(out, n, i + bit);
        mask &= mask - 1;
    }
    return n;
}

static int odd_rough_is_prime(uint32_t n)
{
    /* The private-to-this-pilot invariant is gcd(n, 30) == 1, including
       FLINT's mod-30 table range. No later division can invalidate it. */
#ifdef WORD32_PUBLIC_PRIME
    return n_is_prime(n);
#else
    return n_is_prime_odd_no_trial(n);
#endif
}

static void finish_rough(n_factor_t *out, uint32_t n, int use_fermat)
{
    size_t i = FRONT_END;
    while (n >= SMALL_LIMIT) {
        if (i == PRIME_COUNT || (uint32_t)primes[i] * primes[i] > n ||
            odd_rough_is_prime(n)) {
            append(out, n, 1);
            return;
        }
        /* n is composite. Test primality again only after a factor changes n.
           The trial fallback must find a divisor at most floor(sqrt(n)). */
        int search_square = use_fermat;
        for (;;) {
            if (i == PRIME_COUNT)
                abort();
            uint32_t p = primes[i];
            if (p * p > n)
                abort();
            if (search_square && (uint64_t)p * p * p > n) {
                /* All smaller primes were excluded. A composite with all
                   prime divisors >= p and n < p^3 has exactly two factors. */
                uint32_t f = fermat_wheel_split(n);
                if (f) {
                    uint32_t q = n / f;  /* f is the smaller factor */
                    append(out, f, q == f ? 2 : 1);
                    if (q != f)
                        append(out, q, 1);
                    return;
                }
                search_square = 0;
            }
            uint32_t reduced = remove_prime(out, n, i++);
            if (reduced != n) {
                n = reduced;
                break;
            }
        }
    }
    finish_small(out, n);
}

static void factor_front(n_factor_t *out, uint32_t n, int blocked, int use_fermat)
{
    out->num = 0;
    n = strip_twos(out, n);
    n = remove_prime(out, n, 1);  /* 3 */
    n = remove_prime(out, n, 2);  /* 5 */
    for (size_t i = FRONT_BEGIN; i < FRONT_END && n >= SMALL_LIMIT; i += FRONT_BLOCK) {
        if (blocked) {
            n = strip_front_block(out, n, i);
        } else {
            for (size_t j = 0; j < FRONT_BLOCK; ++j)
                n = remove_prime(out, n, i + j);
        }
    }
    /* At this point n is either small, or every prime through 149 was tried. */
    finish_rough(out, n, use_fermat);
}

static void front_scalar_trial(n_factor_t *out, uint32_t n)
{
    factor_front(out, n, 0, 0);
}

static void front_block8_trial(n_factor_t *out, uint32_t n)
{
    factor_front(out, n, 1, 0);
}

static void front_block8_fermat(n_factor_t *out, uint32_t n)
{
    factor_front(out, n, 1, 1);
}
