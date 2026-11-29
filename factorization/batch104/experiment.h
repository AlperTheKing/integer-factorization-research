#ifndef BATCH104_EXPERIMENT_H
#define BATCH104_EXPERIMENT_H
#include <gmp.h>
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>

typedef __uint128_t Word;
enum { SMALL_BOUND = 65521, PRIME_SLOTS = 32 };
typedef struct {
    Word prime[PRIME_SLOTS];
    uint8_t exp[PRIME_SLOTS];
    unsigned count;
} Factors;

static inline void factor_add(Factors *out, Word p, unsigned e)
{
    if (p < 2 || !e || e > 104) abort();
    for (unsigned j = 0; j < out->count; ++j) {
        if (out->prime[j] == p) {
            if (out->exp[j] + e > 104) abort();
            out->exp[j] += (uint8_t)e;
            return;
        }
    }
    if (out->count >= PRIME_SLOTS) abort();
    unsigned i = out->count++;
    out->prime[i] = p;
    out->exp[i] = (uint8_t)e;
}

static inline void word_to_mpz(mpz_t z, Word n)
{
    const uint64_t words[] = {(uint64_t)n, (uint64_t)(n >> 64)};
    mpz_import(z, 2, -1, sizeof(uint64_t), 0, 0, words);
}

static inline Word word_from_mpz(const mpz_t z)
{
    uint64_t words[2] = {0};
    size_t count;
    if (mpz_sgn(z) < 0 || mpz_sizeinbase(z, 2) > 128) abort();
    mpz_export(words, &count, -1, sizeof(uint64_t), 0, 0, z);
    return ((Word)words[1] << 64) | words[0];
}

void back_init(void);
void back_clear(void);
/* Append all prime factors of n to out. use_pari=0 chooses FLINT. */
void back_factor(Word n, Factors *out, int use_pari);
/* n is one or is provably free of primes <= SMALL_BOUND. */
void back_rough(Word n, Factors *out, int use_pari);
void back_trial(Word n, Factors *out);
/* Rigorous primality check for a single proposed factor. */
int prove_prime(Word n);
void proof_clear(void);
/* Modes 0, 1, 2 use scalar, ordinary-tree, or scaled-tree reductions. */
void batch_init(void);
void batch_clear(void);
size_t batch_owned_bytes(void);
void batch_factor(const Word *in, Factors *out, size_t count, int mode, int backend);
#ifdef BATCH104_QS
#ifndef BATCH104_ECM
#error "MPQS comparisons require the ECM controls"
#endif
void qs_init(void);
void qs_clear(void);
unsigned qs_parts(Word n, Word parts[PRIME_SLOTS]);
void qs_policy_rough(Word n, Factors *out, int policy);
void qs_policy_composite(Word n, Factors *out, int policy);
#endif
#ifdef BATCH104_ECM
uint64_t ecm_cofactor_seed(Word n);
int ecm_rough_prime(Word n);
void buchstab_init(void);
unsigned buchstab_target(unsigned bits);
void ecm_rough(Word n, Factors *out, int strategy);
#endif
#ifdef BATCH104_PROFILE_ECM
#if !defined(BATCH104_ECM) || defined(BATCH104_QS)
#error "BATCH104_PROFILE_ECM requires the ECM benchmark build"
#endif
/* Width ranges are <=64, 65..80, 81..96, and 97..104 bits. */
typedef struct { uint64_t attempts, splits, fallbacks; } EcmEvents;
extern EcmEvents ecm_events[4];
#endif
#endif
