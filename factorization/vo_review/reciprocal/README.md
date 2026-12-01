# Exact inverse division in the 208-bit VO-SIQS candidate evaluator

Two scalar Rust variants replace part of the candidate factor-base stripping in a temporary build of the pinned C engine. Both preserve its exported `vo_siqs208_factor` entry point. The implementation extends its existing 64-bit inverse test to 128-bit positive polynomial residuals. Division and divisibility by precomputed multiplicative inverses are established methods. This experiment tests their placement and cost in this specific engine. [Granlund and Montgomery](https://doi.org/10.1145/178243.178249) · [Lemire, Kaser and Kurz, §3.2](https://r-libre.teluq.ca/1633/1/Faster_Remainder_of_the_Division_by_a_Constant.pdf)

Let $B=2^{64}$ and let $p>1$ be an odd factor-base prime. Precompute $u=p^{-1}\bmod B^2$ and $v=\lfloor(B^2-1)/p\rfloor$. For $0<Q<B^2$, compute $y=Qu\bmod B^2$. Then $p\mid Q$ exactly when $y\le v$. In that case $py$ and $Q$ are congruent modulo $B^2$ and both belong to $[0,B^2)$, hence $Q/p=y$. Conversely the ordinary quotient on a hit belongs to $[0,v]$. Repeating the operation yields the exact valuation and remaining cofactor.

If $\lfloor Q/B\rfloor<p$, the true quotient fits in one word. Put $z=(Q\bmod B)(u\bmod B)\bmod B$. Its product $pz$ already agrees with $Q$ in the low word. The high product comparison therefore decides divisibility and, on a hit, $z$ is the exact quotient. When a chunk remainder already proves divisibility, the comparison can be skipped. Once the cofactor fits in 64 bits, both variants use the one-word test and return directly to the engine's existing downstream stages. The old $u\bmod B$ is lifted by one Newton step. The threshold for the one-word test is the upper word of $v$. [Rust routines](kernel.rs)

## Changes under comparison

- **base** compiles the upstream unmodified C source with scalar flags.
- **chunk** passes the entire stage-one small-prime range for one candidate to Rust. It keeps the existing packed-product remainder screen, uses the 128-bit inverse or known one-word quotient on hits, and returns the final cofactor and packed exponents.
- **direct** performs the stage-one range directly with inverse comparisons, dropping the packed-product remainders.
- Both Rust variants process the stage-three resieve linked list and the extra leading-coefficient primes in a single call per survivor. Stage-three root scanning retains its original loop, score stopping condition, and one-word path. A wide root hit makes one Rust call for its full valuation. The two variants preserve hit order, duplicate indices, score updates, and output capacity limits. Additional context storage is 32 bytes per factor-base slot, plus the 32 small chunk records. The candidate polynomial, sieve, relation and linear algebra routines are the original implementation.

The builder checks SHA-256 of the original C and header against the recorded revision. It emits alternate C integration copies, objects and libraries only to the chosen build directory. The Rust kernels and C variants disable loop and SLP autovectorization. The loader can time exposed entry points with the same input stream. [Build and C integration](build.py)

## Checks

An independent repeated integer division oracle compared **885,498** boundary, prime-power, odd-divisor and randomized 128-bit values with the inverse strip. It exercises one-word, high-word-below-divisor and general two-word membership, as well as already-known divisibility. Another test generated **10,000** batch inputs and checked both stage-one paths and stage-three duplicate hits, score updates, stored indices and valuations, including capacity saturation. On four labeled synthetic 130-bit products, all three complete libraries returned the same nontrivial prime factor and identical values of the 14 nontiming engine counters. Timing is measured by the separate common driver. [Independent arithmetic tests](tests.rs) · [Full-service verification](check_engine.py) · [Example outcomes](engine_check.tsv)

```sh
python3 build.py --source /path/to/neon-factor/src --out /tmp/vo208-reciprocal-math
rustc --edition 2024 --test -O kernel.rs -o /tmp/vo208-check
/tmp/vo208-check --nocapture
python3 check_engine.py --libs /tmp/vo208-reciprocal-math --inputs /path/to/neon-factor/bench/holdout208_inputs.tsv --rows 4
```

The tested C source digest was `ce51ed51f7675de755d9bd48952fa40f1c81b2c80da5251acee6d3d3edbc1c8b` and the header digest was `c961da9eb5388c5b49c80f01ebb80301bc3512180b1b3424d65dd4129063f04d`.
