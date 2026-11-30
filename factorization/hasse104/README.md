# Extracting a factor from an elliptic curve coefficient

For a product of two distinct primes, an elliptic curve can have ordinary reduction at one prime and supersingular reduction at the other. A classical coefficient congruence then makes a particular coefficient vanish at the supersingular prime. We proved conditions for recovering that prime by a gcd and tested the extraction on small integers. Finding a fast way to calculate the coefficient from a large composite input is the outstanding step. [Classical congruence and coefficient algorithms](prior_art.md) · [Nonvanishing proof](coverage.md)

## Selecting a curve using the input

Use a rational elliptic curve with complex multiplication (CM) and fundamental discriminant $D$. On good, unramified inputs $N=pq$, a Jacobi symbol $(D/N)=-1$ guarantees opposite local signs. The corresponding curve has the required two reduction types. A fixed list of nine discriminants supplied such a curve on all 132 public inputs of 72–104 bits. This census used only $N$ for selection and used certified factors to audit the result. The coefficient itself was not evaluated on these 132 inputs. [Input-level coverage and reference weights](coverage.md)

The list also has an exact limiting coverage under a specified input distribution. Let $M=8\cdot3\cdot7\cdot11\cdot19\cdot43\cdot67\cdot163$. For each of the seven odd primes $d$ dividing $M$, quadratic reciprocity gives $(-d/r)=(r/d)$ at an odd prime $r$ coprime to $M$. Exactly half the units modulo $d$ have each sign. The pair $(-4/r),(-8/r)$ takes all four sign pairs on the four odd residue classes modulo 8. By the Chinese remainder theorem the 512 joint sign patterns have equal multiplicity among the units modulo $M$. By the prime number theorem in fixed arithmetic progressions each pattern has limiting share $1/512$ among primes in $[X,2X]$ as $X$ tends to infinity. The finitely many primes of bad reduction have zero limiting share. For two distinct primes drawn uniformly from that interval, the limiting probability of finding a mixed curve on this list is therefore **511/512**. This density uses classical prime distribution and does not require RH. It estimates curve availability, with no implication for the time to extract a factor. [Prime number theorem in arithmetic progressions](https://academic.csuohio.edu/soprunov-ivan/wp-content/uploads/sites/93/2023/02/primes.pdf)

For an explicit miss, $136921=269\cdot509$ has the same nine signs at both primes. All nine model-discriminant unit checks pass and every Jacobi symbol is $+1$.

Dirichlet GRH gives a different guarantee on the search for a small character witness. A witness from that theorem need not determine any member of this nine-field list. [Small-witness experiment and the exact hypotheses](../character104/README.md)

## Extracting the factor

For the cubic $f$ of the curve, write $h_N(T)=[X^{N-1}] f(X+T)^{(N-1)/2}$. If $p$ is supersingular, $q$ ordinary, and $p<4q$, then $h_N$ is the zero polynomial modulo $p$ and a nonzero polynomial modulo $q$. One may evaluate at an integer, or reduce modulo a monic quadratic in $T$ and take the gcd of both remainder coefficients with $N$. Sampling the quadratic's two coefficients uniformly modulo $N$ gives a computable success bound in the proof. The random choice uses neither factor. [Proof and bounds by input shape](coverage.md)

- For $N=35$, the curve $f=X^3-X$ and shift 1 give $h_N(1)=14\bmod35$, exposing 7. For the 143 pairs of primes at most 97 with opposite signs modulo 4, this one fixed shift recovered a factor on 132. [Exact integer-binomial implementation](hasse.rs)
- With $N=95$ and $f=X^3+2X$, all 95 integer shifts give zero. Reducing $h_N(T)$ modulo $T^2-2$ gives $38T\bmod95$, exposing 19. Ten of the 25 quadratic choices modulo 5 succeed in this example. On a separate enumeration of 27 curve/input pairs, 6,254 of 6,363 quadratic choices gave a proper factor and every pair satisfied the bound. The Rust reference uses division-free expansion with quadratic work and linear storage in the numerical value of $N$. [Quadratic reference and exhaustive checks](quadratic.rs)

## Cost of computing the coefficient

Two further constructions replace the coefficient with a deterministic gcd on every input for which the nine-field selector succeeds. A single input-dependent class polynomial suffices. PARI and FLINT give the predicted factors on small controls. On all 132 larger inputs an explicit reduced-form count puts the degree of that polynomial above twenty million. On a separate 16-input panel at 12–20 bits, certified evaluation at one point with an exact cube-root shortcut reduced the average time by 4.94× relative to forming the polynomial. FLINT factored the same inputs in under a microsecond on average. On the 72–104-bit panel the first 1,024 leading coefficients in our form scan already took 678 µs on average. Complete MPQS took 323 µs in the paired run. Computing the residue efficiently at these widths remains open. [Timings, code and full-output checks](scalar_bench.md) · [Paired prefix comparison](prefix.md) [Derivations, independent controls and representation bounds](cm_value.md)

We tested a shortcut at the full 72–104-bit sizes. Given an integer shift, reduce the power of the cubic modulo $X^m-\epsilon$ and extract the slot containing exponent $N-1$. This folds other exponents into the slot. It changes the coefficient in the expansion variable $X$. The exact quadratic test above uses the translation variable $T$ after extracting the desired coefficient in $X$.

The panel used two cubics ($X^3-X$, $X^3+1$), shifts 1 and 2, $m$ in $\{1,2,4,8,16\}$, and both signs. Of 5,280 input/configuration pairs, 4,950 gave gcd 1 and 330 gave the whole input. No input produced a proper gcd. The independent direct expansion agreed on 2,000 small configurations. Even with free preprocessing and free folded powers, this restricted panel of shortcuts followed by the same fallback would save zero of its calls. [All forty configurations](fold.tsv) · [Scalar Rust implementation](fold.rs) · [An exact counterexample where folding loses a factor](prior_art.md)

On the same 132 inputs, the mean of the per-input medians for the width-selected MPQS/TinySIQS128 reference was 314.809 microseconds. To beat this reference tenfold with an algorithm that evaluates the exact coefficient, the mean complete cost including curve selection, retries, and any fallback must be at most 31.481 microseconds. For twentyfold it must be at most 15.741 microseconds. These are target budgets derived from one recorded comparison. We have no end-to-end speed measurement for the exact route at those widths. [Six repetitions per input and engine](../reference104/replication-cases.tsv)

## Reproduction

Run from the repository root with a Rust compiler and Python 3.

~~~sh
rustc --edition=2021 -O --test factorization/hasse104/hasse.rs -o /tmp/hasse-scalar-tests
/tmp/hasse-scalar-tests --test-threads=1
rustc --edition=2021 -O --test factorization/hasse104/quadratic.rs -o /tmp/hasse-quadratic-tests
/tmp/hasse-quadratic-tests --test-threads=1 --nocapture
rustc --edition=2021 -O factorization/hasse104/quadratic.rs -o /tmp/hasse-quadratic
/tmp/hasse-quadratic
python3 -B factorization/hasse104/coverage.py
rustc --edition=2021 -O --test factorization/hasse104/fold.rs -o /tmp/hasse-fold-tests
/tmp/hasse-fold-tests --test-threads=1
rustc --edition=2021 -O factorization/hasse104/fold.rs -o /tmp/hasse-fold
/tmp/hasse-fold < factorization/reference104/replication-inputs.tsv | diff - factorization/hasse104/fold.tsv
~~~
