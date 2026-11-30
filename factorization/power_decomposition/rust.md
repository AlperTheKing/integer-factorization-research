# Exact scalar power decomposition

For each positive integer `n > 1` the output is the unique pair `(b, k)` such that `b^k = n`, `b > 1`, and `k` is maximal. If the prime factorization is given, this exponent equals the gcd of its multiplicities. The public function receives only the integer. For 1 it returns the chosen convention `(1, 1)`. These methods find the exact decomposition before any further factorization or A4 check. [Scalar implementation](power.rs)

## Excluding exponents with a word-sized residue

For the odd primes 3, 5, 7, 11, 13, 17, 19, 23 and 29, the product of their squares is 10,464,232,622,576,958,225. Method 1 obtains all nine residues modulo the prime squares from one remainder modulo this product. A one-limb input supplies the residues directly. The even-input test first returns exponent one for $n\equiv 2\pmod 4$. An odd input whose residue modulo 8 differs from 1 excludes exponent 2.

For each prime $p$ in the product, if $p\mid n$ and $p^2\nmid n$, the maximal exponent divides the valuation 1. Otherwise a 4,786-byte read-only table filters the possible prime divisors $q\le 29$ of the maximal exponent. Its entries record allowed residues of $x^q\bmod p^2$ for $q\mid p(p-1)$. The compiler constructs these columns by direct enumeration. On units the power map is a permutation whenever $q\nmid p(p-1)$, and zero is a power. The remaining nonunit case $p\parallel n$ has already returned. Consequently a cleared bit is a proof that $q$ does not divide the maximal exponent.

When $n$ is even, its exact 2-adic valuation $v$ bounds the exponent by divisibility. For odd $n$ divisible by any prime in the product, the implementation obtains one such valuation with GMP. It removes every excluded prime from $v$, attempts the full remaining exponent, then tests its prime divisors with exact integer roots if needed. Every removed divisor is impossible by the residue tests, so every actual exponent divides the remaining bound.

When $n$ is coprime to all primes through 29, every base greater than one is at least 31. Therefore any exponent is at most `floor(log2(n))/4`, rounded down. If the integer bound is below 31, the surviving prime exponents in the table exhaust the possibilities. For larger bounds, the program first calls GMP's exact perfect-power predicate, then tries surviving prime roots in increasing order for a positive result. It continues taking an exact root of each candidate degree as long as possible. Once a degree fails it can never become possible by removing other degrees, since an exact power of a $q$-th power is itself a $q$-th power. The product of all removed prime degrees is therefore maximal. Method 0 uses the same prime-root principle with the GMP predicate and the elementary `floor(log2(n))` bound.

## Build and check

The C ABI is `int pp_rust(mpz_ptr base, mpz_srcptr n, unsigned method)`. Both GMP arguments must be initialized. Input and output may refer to the same GMP integer. A positive return value is the maximal exponent and the base is written to the first argument. Invalid arguments or nonpositive input give `-1`. An exponent exceeding the ABI's signed integer range gives `-2`. The general arithmetic uses GMP with nail-free 64-bit limbs on LP64 Unix. The Rust compiler uses a generic CPU target and disables loop and SLP vectorization. GMP is shared with the comparison methods. [Compiler, flags and binary hashes](rust_build.json)

```sh
python3 -B rust_build.py
python3 -B rust_check.py
```

The builder defaults to the Homebrew GMP library directory. Supply `--gmp-lib` to build against a different GMP installation, and supply `--gmp` to the checker to use the matching shared library. The default binary location is `/tmp/power-decomposition`. The checker derives all decompositions through 65,536 from sieved prime multiplicities. Independent Python binary searches check arbitrary inputs and near powers. Additional cases have mathematically specified maximal exponents. The wide checks exercise in-place and separate outputs. Across both methods 134,921 checks passed, with inputs up to 359,020 bits. [Oracle and test cases](rust_check.py) · [Test results](rust_check.json)
