# Two valid single-large-prime relations rejected by the log filter

The 128-bit and 208-bit SIQS implementations each discard a candidate that their own downstream code stores as a valid single-large-prime (1LP) relation if that candidate alone can pass the post-stripping log filter. Both candidates reached the filter under the default parameters. Independent division recovers exactly the sieve score in each case. Both relations obey the configured large-prime bound.

| Engine | Labelled input | Post-stripping value | Source guard comparison | Actual outside prime | Large-prime limit |
|---|---|---|---|---:|---:|
| 128 | 60-bit public holdout, row 0 | 23² · 41 · 239 · 3019 | 51 − 27 = 24 > 23 | 3019 | 7712 |
| 208 | 130-bit validation panel, first input | 73 · 157 · 353 · 941² · 2251 · 83417 | 69 − 42 = 27 > 20 | 83417 | 157580 |

The sieve, parabola and tile bytes give 129 − 92 − 10 = 27 at position 260 and 128 − 77 − 9 = 42 at position 9589. Primes 23 and 941 each occur twice and contribute a single weight. No wrapping or clamping is needed to explain either score. The stored factor exponents, sign and outside prime independently reconstruct each polynomial relation exactly. [Input and polynomial values](cases.json) · [Source replay output](replay.txt)

## Which part of Theorem 5 needs qualification?

Let the residual value after small-prime and polynomial-prime stripping be $q=r\prod_i p_i^{e_i}$, where the product runs over the distinct explicitly sieved divisors and $r$ is the desired outside cofactor. Let $S=\sum_i w_i$ and let $\alpha$ denote the logarithm scale. Then

$$
\alpha\log_2 q-S
=\alpha\log_2 r+
\sum_i\left((e_i-1)\alpha\log_2 p_i+\alpha\log_2 p_i-w_i\right).
$$

Using a source approximation for the first logarithm adds its signed approximation error. Thus a rejection threshold based on the distinct-prime score is lossless **if** its slack bounds the combined error over all admissible candidates. The theorem assumes this bound. The proof gives no bound that justifies the constants used by the two engines. For abstract residuals $q=p^e$, the omitted contribution grows with $e$ even when the outside cofactor equals one. For the tested engines the two source-level witnesses above settle the fixed-slack claim directly. Each observed loss is a **partial relation** with one outside prime. Loss of a relation that factors entirely over the base was not observed in these replays.

The exact sum over distinct sieved divisors and the bottom-up scan termination still follow under the stated accounting assumptions. The top-down zero-sum termination also requires all active weights to be positive, as the proof assumes. The primality deduction for a residual below the square of the largest base prime still follows once all possible smaller prime divisors are exhausted. In the 208-bit source the log guard additionally precedes stripping extra powers of polynomial primes outside the small-prime chunks. Neither witness needs this additional source-order issue.

These examples establish loss of relations. The [separate 178-input study](../recheck/README.md) measures the frequency and cost of recovering them in the smaller engine. In the wide engine the [survivor-score lemma](survivor-score.md) gives a conditional upper bound of 310 on the raw score. A byte with its high bit set could only have wrapped if the raw score were at least 384. This addresses byte wrapping for surviving positions in valid default polynomial families. Repeated-prime credits require their own bound.

## Reproduction

Run `python3 verify.py` from this directory to verify the two labels as products, polynomial identities, exact cofactors, primality of the outside primes, integer sieve weights, source log approximation and threshold. With the audited sources available, add `--source /path/to/neon-factor/src` for a C replay. The script pins the two C source hashes and instruments temporary copies. Its first run retains every original rejection and logs the selected one. Its second run bypasses the same guard for the selected tuple alone and stops after the source has written the relation to its own factor pool. The script verifies that the stored exponents and the outside prime multiply to $2A|Q(x)|$. [Verification script](verify.py)

Source locations in the pinned revision are `THEORY.md` §5, `src/vo_siqs128.c` lines 1579, 1816 and 2037, and `src/vo_siqs208.c` lines 1640, 1758 and 2101. The 60-bit input comes from `bench/holdout_inputs.tsv` in that checkout. The 130-bit input comes from the separate [validation panel](../measure/first.tsv).
