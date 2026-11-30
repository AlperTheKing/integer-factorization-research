# Using odd-order collisions to combine quadratic-sieve relations

A sieve relation supplies an explicit square root of a product of labels modulo the integer being factored. An odd exponent from an order test can make two *different* labels equal. When this happens, the two columns can be merged in the parity matrix, and a formerly unusable combination of rows can supply a factor. A numerical example is given below. On **132 ordinary balanced semiprimes at 72–104 bits**, even permitting every positive integer through 16,384 as a label yielded **zero such mergers** for the full tested family of odd exponents. This makes an exact distinction between existence of the mechanism and its relevance in the tested range. [Exact per-input counts](spectrum.tsv) · [Input generation and reference implementations](../../reference104/matched_new.md)

A follow-up permits products of labels and proves a height exclusion for **every odd exponent in the equal-local-order case**. On the same 132 inputs, seven allow positive triples of arbitrary labels through 16,384, while zero admit positive triples of prime labels at that bound. A new factor-blind row algorithm was timed separately on 132 fresh products. [Product relations, exact counts and cost ceilings](product_relations.md) · [Native benchmark](divisor_bench.md)

## Which operations can be shared?

| Method | Strength to reuse | Limiting step | Design consequence |
|---|---|---|---|
| Fermat and Lehman | A small difference of squares yields a factor in one gcd. Multipliers offer more ways to obtain small differences. | Two moderately different primes can require many coordinates before a single square appears. | Keep a near-square as a relation even if its right side is a nonsquare. [Lehman](https://doi.org/10.1090/S0025-5718-1974-0340163-2) |
| Pollard rho and Brent's variant | Two residues can coincide modulo just one hidden prime. A gcd then exposes it. | The collision time depends on the size of the prime and a failed walk gives few reusable relations. | Distinguish one-prime collisions, which already give a factor, from equalities modulo the full input. [Brent](https://maths-people.anu.edu.au/brent/pub/pub051.html) |
| Pollard p−1 and Williams p+1 | A smooth exponent kills part of a local group. | The local order may have a large unsmoothed part. Multiplicative and norm-one group elements obey different group laws. | Use multiplicative exponentiation on the rational sieve labels. Transferring a p+1 element would require a compatible map into its group. [Pollard](https://www.cambridge.org/core/journals/mathematical-proceedings-of-the-cambridge-philosophical-society/article/theorems-on-factorization-and-primality-testing/6762E84DBD34AEF13E6B1D1A8334A989) · [Williams](https://doi.org/10.1090/S0025-5718-1982-0658227-7) |
| ECM | Changing the curve changes the local order and gives repeated chances for a small factor. | Curve operations cost time and points on different curves cannot simply be multiplied as sieve labels. | A second experiment embeds a sieve-supplied square root in an elliptic-curve point and recovers a sign hidden by its x-coordinate. [Lenstra](https://pages.cs.wisc.edu/~cs812-1/Lenstra1987.pdf) · [Signed endpoint experiment](../method_fusion/elliptic_sign.md) |
| CFRAC, MPQS and SIQS | Many cheaply generated square congruences share small primes. Linear algebra combines individually incomplete rows. | A label with odd multiplicity blocks a dependency. Traditional large-prime cycles need matching labels. | Let sign-preserving exponentiation identify labels before parity elimination. Charge the cost of detecting those equalities and compare to ordinary elimination on the same rows. [Lenstra and Manasse](https://doi.org/10.1090/S0025-5718-1994-1250773-9) · [FLINT's implementation](https://flintlib.org/doc/algorithms/number-theory/quadratic-sieve.html) |
| General number field sieve | Rational and algebraic relations from different number systems are mapped to the same residue ring. Its asymptotic advantage comes from smoothness on two sides. | Polynomial selection, collecting simultaneous smooth values, and algebraic square-root extraction have substantial costs. | A combined relation needs a common residue map and an explicit root on each side. Importing a second arithmetic without paying for its relation supply would give an unfair comparison. [Buhler, Lenstra and Pomerance](https://scholarlypublications.universiteitleiden.nl/handle/1887/2149?m=9940748453702711&rep=01) |

Sieve/other-method combinations have a history. Bradford and Wagstaff's SQUFOF2 uses sieving to produce a square form and then traverses a form cycle. Here we test a different operation, merging columns by equality of powered labels. The underlying homomorphism, square congruences and gcd extraction are classical. The present experiment does not establish publication priority. [Bradford and Wagstaff](https://homes.cerias.purdue.edu/~ssw/squfof2.pdf)

## Certificate and preservation theorem

Work in the units modulo odd squarefree N. A nonunit found during a gcd check is already a possible factor. Suppose the collected rows satisfy

$$x_i^2 \equiv s_i^2\prod_j a_j^{e_{ij}}\pmod N.$$

Here a sign, when needed, is the label −1. Include 1 as a neutral label. Choose an odd M, form $h_j=a_j^M\bmod N$, group equal nonneutral images, and drop images equal to 1. Pick a set I of rows whose summed exponents $E_c$ in each remaining image class c are even. Then the following two values have equal squares modulo N:

$$X=\prod_{i\in I}x_i^M,\qquad Y=\left(\prod_{i\in I}s_i^M\right)\prod_c h_c^{E_c/2}.$$

The proof is multiplication of the powered row identities. Whenever the signs of X/Y differ at two prime factors of N, $\gcd(X-Y,N)$ is proper. Equivalently, if $a^M=b^M$, then $u=a/b$ satisfies $u^M=1$ and $u^{(M+1)/2}$ is a known square root of u. One may normalize by these roots and operate on the representatives. The neutral column must be included when checking whether any new dependency was created.

For each original square dependency the two candidate square roots are the original pair raised to M. Odd M preserves each local sign, hence also its split on squarefree N. If all label images are distinct including the neutral label, the projected parity kernel is exactly the original parity kernel. On such an input the operation can supply **no additional factor from any subset** of the admitted rows. More generally the increase in nullity is the dimension of the intersection of the original parity map's image with the kernel of the column-merging map. This follows directly by applying the merging map to each original parity vector.

The event is interpretable as an order test on a sieve-derived base. Choose one representative label in each nonneutral class. Before exponentiation, take the quotient S of the product of row numerators by the product of the square factors and representative labels at half the summed exponents. Then $S^{2M}=1$ and the extracted factor is $\gcd(S^M-1,N)$. Finding a factor in this way is evidence for a shared certificate. It does not by itself demonstrate a stronger order-finding algorithm.

For example, $717^2-190\cdot2701=29\cdot31$. The row has two odd columns. Modulo 2701 both labels cube to 80, and $717^3$ is 1745. Then $\gcd(1745-80,2701)=37$ and $\gcd(1745+80,2701)=73$. The single unpowered row cannot produce a square dependency. This small example also yields to simpler independent methods: $55^2-2701=18^2$, and $\gcd(29^6+1,2701)=37$. The example certifies the algebra and supplies no speed comparison.

A short consecutive-row certificate and stronger comparison controls are given in the separate witness audit. A genuine extra dependency in the projected matrix may still be discovered by a different choice of ordinary order-test bases. [Consecutive rows and exhaustive controls](witness.md)

## Can one force the equality by constructing small labels?

Suppose $|a|,|b|\le H$ are distinct unit labels, with $\gcd(a-b,N)=1$, and their ratio has order an odd prime $r$ modulo each of the two primes dividing $N$. Then
$$
N\mid \Phi_r(a,b)=a^{r-1}+a^{r-2}b+\cdots+b^{r-1},
\qquad N\le rH^{r-1}.
$$
Indeed $a^r-b^r=(a-b)\Phi_r(a,b)$, and the first factor is invertible modulo $N$. For odd prime $r$ the displayed integer is nonzero for distinct real integers $a,b$ with $b\ne0$. The triangle inequality bounds it by $rH^{r-1}$ in absolute value. For $r=3$ this is the positive norm $a^2+ab+b^2$. Thus even if a primitive cube root modulo $N$ were supplied for free, arranging the required congruence with two small rational integer labels would require $H\ge\sqrt{N/3}$. With $H=16,384$, both $r=3$ and $r=5$ are impossible throughout the 72–104-bit range. This obstruction is independent of the measured sample.

More generally, a global equality puts the two local orders of $a/b$ among divisors of $M$. If those orders differ, one has a larger valuation at a prime dividing $M$; dividing $M$ by a suitable power of that prime keeps exactly one local order as a divisor. A gcd at that smaller exponent already splits $N$. If both orders equal $d>1$, then both primes divide the homogeneous cyclotomic value $\Phi_d(a,b)$: modulo either prime the ratio has exact order $d$ and that prime is coprime to $d$. The characteristic-zero factorization into $\varphi(d)$ primitive-root factors gives $N\le(2H)^{\varphi(d)}$. This gives a necessary label size for the global collisions that survive exponent descent. It supplies no general lower bound for factoring by other means.

## Why the bounded label family fails on the ordinary panel

For the study, M is the least common multiple of the positive odd integers at most B. The values of B were 3, 13, 64, 256 and 1,024. The prime-only dictionary contains 1, −1 and all 1,900 primes through 16,384. The enlarged dictionary includes 1, −1 and **every integer from 2 through 16,384**. It is a superset of all base and bounded large-prime labels in this range, including possible composite leftovers. The study used the previously published 132 ordinary inputs, four at each width. It counts mathematical events on each input independently of a choice of sieve rows. Factors printed in the old benchmark serve solely for the retrospective CRT cross-check. [Panel](../../reference104/matched_new-inputs.tsv)

| B | Inputs with a whole-modulus merger, enlarged dictionary | Inputs admitting a proper one-sided pair gcd, prime labels | Same, enlarged dictionary |
|---:|---:|---:|---:|
| 3 | 0/132 | 0/132 | 0/132 |
| 13 | 0/132 | 0/132 | 2/132 |
| 64 | 0/132 | 3/132 | 11/132 |
| 256 | 0/132 | 11/132 | 25/132 |
| 1,024 | 0/132 | 26/132 | 48/132 |

A one-sided equality on a pair a,b gives a proper $\gcd(a^M-b^M,N)$. It is already a p−1-type event on the base a/b. The counts grant every matching pair for free and do not estimate the time to locate it. They do not include second-stage order tests. For uniform independent unit labels in a semiprime modulus $N=pq$, put $\alpha=\gcd(M,p-1)/(p-1)$ and define $\beta$ at q in the same way. Since each local multiplicative group is cyclic, whole-modulus equality has probability $\alpha\beta$ and one-sided equality has probability $\alpha(1-\beta)+\beta(1-\alpha)$. The actual integer dictionaries are structured, so the displayed counts use exact arithmetic.

The Rust program uses the known prime labels to count coincidences in each field. Raising to $\gcd(M,p-1)$ gives exactly the same equality partition as raising to M there. For an independent check of the main exclusion, Python directly computed $a^M\bmod N$ on every input at B=1,024, without using the factors in the exponentiation. Powers of composite labels were obtained by multiplication of their prime-label powers. The full images were injective on **all 16,385 labels on all 132 inputs**. Every smaller tested M divides the largest one; an equality at a divisor exponent persists at a multiple. The same negative result therefore holds for **every odd divisor of the largest tested exponent**, including exponents not explicitly tabulated. Larger dictionaries, different maps, and other inputs are separate questions. [Rust census](spectrum.rs) · [Independent direct-modulus verification](verify.py)

As a control for interpreting the 48 one-sided matches at B=1,024, ordinary first-stage p−1 with the full even exponent and bases 2, 3, 5, 7 and 11 directly split one of the 132 inputs. The large pair search has 47 additional inputs over that particular control. Its many bases and all pair comparisons were free in the census. A practical p−1 implementation can also use a second stage. This comparison measures event coverage only. [Auditable single-base comparison](verify.py)

For a fixed finite dictionary D of distinct nonzero integers and fixed odd M, the integer $\prod_{a<b\in D}(a^M-b^M)$ is nonzero. A new label equality requires N to divide at least one factor in this product. Consequently only finitely many N admit such an equality for the fixed dictionary and exponent. This elementary obstruction leaves open dictionary and exponent families that grow with N; any proposed growth must also account for their evaluation cost.

In a complete scalar Rust prototype on 66 ordinary products, the 45,045-exponent search plus the common TIFA fallback took **533.677 µs** per product. Direct retained TIFA took **208.363 µs**, and the same relation search at exponent 1 took **536.249 µs**. Across 270,336 candidate positions only eight rows passed the small prototype's filters, and none supplied a factor before fallback. The independent all-label calculation above covers the merger question even if a better sieve supplies many more rows from this dictionary. [End-to-end run and memory](solver.md)

~~~sh
rustc --edition=2021 -O -C target-cpu=generic -C no-vectorize-loops -C no-vectorize-slp \
  -C overflow-checks=on spectrum.rs -o /tmp/odd-projection-spectrum
/tmp/odd-projection-spectrum < ../../reference104/matched_new-inputs.tsv | cmp - spectrum.tsv
python3 -B verify.py --direct
~~~
