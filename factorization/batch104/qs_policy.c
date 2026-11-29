#include "experiment.h"
#include "tinyecm_edw.h"
#include "edw_tiny_curves.h"

enum {
    UPSTREAM_FLINT, DIRECT_QS, UPSTREAM_QS, BUCHSTAB_QS, DEFAULT_QS,
    PREFIX_1_QS, PREFIX_4_QS, PREFIX_16_QS, WIDTH_PREFIX_QS
};

/* The pinned upstream source starts with five table curves, then walks the
   GKL family from m0. Table indices alone wrap modulo five in this hook. */
static int prefix_split(mpz_t input, mpz_t factor, unsigned count, uint64_t seed)
{
    uint64_t state = seed * UINT64_C(6364136223846793005) +
                     UINT64_C(1442695040888963407);
    uint32_t m0 = 3 + (uint32_t)((state >> 40) & 255);
    for (unsigned i = 0; i < count; ++i) {
        uint32_t id = i < EDW_TINY_NCURVES ? TECM_EDW_TABLE | i
                                           : m0 + (i - EDW_TINY_NCURVES);
        int stage;
        if (tecm_edw_one_curve(input, id, 125, 3125, factor, &stage)) return 1;
    }
    return 0;
}

/* Called only for proven composite, two-limb, rough inputs. */
static Word ecm_divisor(Word n, int policy)
{
    uint64_t seed = ecm_cofactor_seed(n);
    mpz_t input, factor;
    mpz_inits(input, factor, NULL);
    word_to_mpz(input, n);
    int found;
    if (policy >= PREFIX_1_QS) {
        static const unsigned counts[] = {1, 4, 16};
        found = prefix_split(input, factor, counts[policy - PREFIX_1_QS], seed);
    } else {
        unsigned bits = 128u - (unsigned)__builtin_clzll((uint64_t)(n >> 64));
        unsigned target = bits / 3 - 2;
        if (policy == BUCHSTAB_QS) target = buchstab_target(bits);
        if (policy == DEFAULT_QS) target = 0;
        found = getfactor_tecm_edw(input, factor, (int)target, &seed);
    }
    Word d = 0;
    if (found && mpz_cmp_ui(factor, 1) > 0 && mpz_cmp(factor, input) < 0) {
        Word proposed = word_from_mpz(factor);
        if (n % proposed == 0) d = proposed;
    }
    mpz_clears(input, factor, NULL);
    return d;
}

/* Accept a complete, strictly decreasing split or leave out untouched.
   qs_parts may return composite parts, including repeated perfect-power roots. */
static int qs_split(Word n, Factors *out, int policy)
{
    Word parts[PRIME_SLOTS];
    unsigned count = qs_parts(n, parts);
    if (count < 2 || count > PRIME_SLOTS) return 0;
    Word rem = n;
    for (unsigned i = 0; i < count; ++i) {
        Word q = parts[i];
        if (q < 2 || q >= n || rem % q) return 0;
        rem /= q;
    }
    if (rem != 1) return 0;
    for (unsigned i = 0; i < count; ++i)
        qs_policy_rough(parts[i], out, policy);
    return 1;
}

void qs_policy_rough(Word n, Factors *out, int policy)
{
    if (!n || (n >> 104) || (unsigned)policy > WIDTH_PREFIX_QS) abort();
    if (n <= UINT64_MAX) {
        ecm_rough(n, out, 1);
        return;
    }
    if (ecm_rough_prime(n)) {
        factor_add(out, n, 1);
        return;
    }
    qs_policy_composite(n, out, policy);
}

/* The caller has proved that n is a two-word rough composite. */
void qs_policy_composite(Word n, Factors *out, int policy)
{
    if (policy != DIRECT_QS) {
        int level = policy;
        if (policy == WIDTH_PREFIX_QS)
            level = n >> 96 ? PREFIX_16_QS : PREFIX_4_QS;
        Word d = ecm_divisor(n, level);
        if (d) {
            qs_policy_rough(d, out, policy);
            qs_policy_rough(n / d, out, policy);
            return;
        }
    }
    if (policy != UPSTREAM_FLINT && qs_split(n, out, policy)) return;
    back_rough(n, out, 0);
}
