# Two exact prefix certificates for merging labels by odd powers

On the first six consecutive monic quadratic-sieve positions for $N=647866397$, ordinary square-parity elimination has zero nonempty dependencies. Raising the labels and roots to the 31st power makes two distinct primes coincide modulo $N$. Exactly one of the 63 nonempty row subsets then gives a square, and its two gcds are **9,239 and 70,123**. Within this prefix, all equal-exponent pair tests on the raw primes and row roots described below miss both factors. A square-normalized pair test and Pollard's $p-1$ method both recover a factor. [Every row, parity dependency and control](witness-results.txt)

## Six consecutive monic rows

Write $x_i=\lfloor\sqrt N\rfloor+i$ and $v_i=x_i^2-N$. All six $v_i$ are positive nonsquares and both $x_i$ and $v_i$ are coprime to $N$. The table retains every position, including rows with large prime factors.

| $i$ | $x_i$ | Factorization of $v_i$ |
|---:|---:|---|
| 1 | 25,454 | 39,719 |
| 2 | 25,455 | $2^2\cdot139\cdot163$ |
| 3 | 25,456 | 141,539 |
| 4 | 25,457 | $2^2\cdot13\cdot3701$ |
| 5 | 25,458 | 243,367 |
| 6 | 25,459 | $2^2\cdot73571$ |

For each label $\ell$, form $L_\ell=\ell^{31}\bmod N$. There is exactly one merger, $L_{73571}=L_{243367}=78734973$. Rows 5 and 6 together then give

$$X=(25458\cdot25459)^{31}\bmod N=179737619,\qquad
Y=L_2 L_{73571}\bmod N=392816676.$$

We obtain $\gcd(X-Y,N)=9239$ and $\gcd(X+Y,N)=70123$. For every nonempty row subset the verifier counts the exponents of each distinct modular label. A subset closes precisely when all counts are even. It checks $X^2=Y^2\bmod N$ and evaluates both signed gcds for each closed subset, at $M=1$ and at $M=31$. The first five projected rows have zero dependencies. The first six have the single dependency above.

## What the direct controls recover

Let $S$ contain 1, every prime in the table (including 2) and all six $x_i$. For every distinct $a,b\in S$, both $\gcd(a^e-b^e,N)$ and $\gcd(a^e+b^e,N)$ miss the factors for **all** $e=d\,2^j$ with $1\le d\le31$ and $j\ge0$. In particular this includes single bases against 1. It suffices to test $j=0,1$ here. Both prime factors of $N$ are 3 modulo 4. After one squaring, the order of a unit ratio modulo either factor is odd. Further squaring preserves whether it equals 1 and it cannot equal $-1$. The verifier applies the same argument using the larger of the two 2-adic valuations of $p-1,q-1$ for a general certificate.

More general controls do split this input.

- **Removing visible square factors.** The normalized row roots for rows 5 and 6 are $25458$ and $25459/2$ modulo $N$. Their signed 31st powers recover both factors directly. This is the same underlying relation as the projected two-row certificate.
- **Comparing different exponents.** Comparing powers with both exponents in $\{1,31\}$ on $S$ finds no factor. Allowing the two exponents to differ in $\{1,2,31,62\}$ gives $\gcd(13^{62}+25457^{31},N)=70123$. Allowing all exponents up to 31 already gives $\gcd(243367^6+163^5,N)=9239$.
- **Conventional factoring controls.** With base 2, Pollard's stage-one check $\gcd(2^{\mathrm{lcm}(1,\ldots,B)}-1,N)$ first splits at $B=31$, giving 70123. Ascending Fermat search first splits at $x=(9239+70123)/2=39681$, its 14,228th position. The two primes of an odd semiprime give its unique nontrivial difference-of-squares representation.

## A four-row projected dependency

For $N=1978237$ and $M=13$, the six consecutive $x_i=1407,\ldots,1412$ give right sides $2^2\cdot353,\ 3\cdot1409,\ 2^2\cdot3\cdot587,\ 7\cdot1409,\ 2^2\cdot3\cdot7\cdot151,\ 3^2\cdot1723$. Each row is a unit and each right side is a nonsquare. The ordinary matrix has zero nonempty dependencies. The modular labels of 151 and 1723 alone coincide at 1411711. The unique projected dependency uses **rows 2, 4, 5 and 6**. Its roots 1719299 and 1735971 give 521 and 3797. This certificate shows that a projected dependency can require four rows even with every prefix position retained.

There are inexpensive direct factors here. The mixed comparison $\gcd(151+1412,N)=521$ suffices. Among prime labels, doubling twice already gives $\gcd(151^4+1409^4,N)=521$. Among the raw bases, $\gcd(1411^{52}+1,N)=521$. Base-2 Pollard $p-1$ first splits at $B=13$. The enumeration logs the controls separately to distinguish dependence length from factoring cost.

## Scope and reproduction

These were selected examples among small constructed semiprimes with prime factors congruent to 1 modulo the trial exponent. Choosing the inputs and exponents this way favours detectable label collisions. The certificates establish finite algebraic possibilities. They give neither a frequency for ordinary inputs nor an end-to-end speed comparison. The verifier generates every row from $N$, factors the small right sides by trial division, and uses the recovered factor pair to verify primality and the endpoint for the doubling controls. [Scalar Rust verifier](witness.rs)

~~~sh
rustc --edition=2021 -C overflow-checks=on witness.rs -o /tmp/odd-projection-witness
/tmp/odd-projection-witness | cmp - witness-results.txt
~~~
