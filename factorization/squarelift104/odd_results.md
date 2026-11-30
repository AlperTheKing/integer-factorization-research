# Can odd powers give an earlier factor?

A rational cube root can recover a factor from a quadratic-sieve relation that fails the single-row square test. For example, $27^2-721=8$ and $27^2/8=(9/2)^3$. Reducing $9/2$ modulo 721 gives a cube root of one. Taking $\gcd(9-2,721)=7$ gives $721=7\cdot103$. This suggested trying odd degrees on ordinary relations instead of waiting for a square. We obtained a complete exclusion on the three recorded SIQS streams and a separate size bound for single-row congruences of odd powers. [Root criterion and literature](odd_theory.md)

## Testing every odd exponent at once

We captured every accepted $(u,v)$ with $u^2\equiv v\pmod N$ through TIFA's normal completion on 396 distinct balanced semiprimes of 72–104 bits. The panels contain 65,788 accepted rows in total, including 22 duplicates of the same signed rational $h=u^2/v$ within their respective inputs. Both terms are units modulo the input. For all 396 inputs the valuation rows of the distinct $h$ are linearly independent modulo **every odd prime**. This proves that every rational odd-degree root obtained by multiplying or dividing powers of these generators already reduces to 1 modulo $N$. It covers every prefix and arbitrarily many successive odd roots. [Original signed row values and order](odd-rows.tsv.gz) · [Source capture and integrity checks](odd_rows.py) · [Per-input counts](odd-row-counts.tsv)

| Input panel | Semiprimes | Native accepted rows | Distinct native rationals | Distinct rationals after changing representatives |
|---|---:|---:|---:|---:|
| Expanded TIFA 0.5.1, original | 132 | 21,924 | 21,911 | 375,232 |
| Expanded TIFA 0.5.1, second sample | 132 | 21,916 | 21,913 | 374,921 |
| Combined TIFA 0.5.2 | 132 | 21,948 | 21,942 | 380,729 |

The capture uses the integer numerator actually retained by the library, including its unreduced representative for some matched large-prime rows. We therefore also tested alternatives for the same modular square root. Let $c_b$ be the centered remainder of $bu$ modulo $N$. We included all $u+jN$ and $c_1+jN$ with $-2\le j\le2$, and all $(c_b+jN)/b$ with $b\in\{2,3,5,7,11,13\}$ and $-1\le j\le1$. Each replacement $a/b$ gives the generator $a^2/(b^2v)$. We allowed all replacements for all rows **simultaneously**, removing exact rational duplicates. Each of the 396 enlarged systems still had full row rank at every odd prime. This result covers the specified choices of representatives. [Counts and ranks for each system](odd-rank.tsv)

Two checks establish the rank claims. On every native system, a verifier finds a square submatrix in compressed valuation coordinates whose determinant is a signed power of two. The compressed columns are integer combinations of actual prime-valuation columns. A separate implementation replays the selected columns and recomputes every signed determinant. [Certificates and verifier](odd_smith.md) · [396 exact minors](odd-minors.jsonl.gz)

In the enlarged systems, we first remove every denominator prime from each numerator, then find prime factors private to a single remaining numerator using gcds. If the gcd of the multiplicities in its private part is a power of two, the row coefficient in a dependency must vanish modulo every odd prime. Testing for exact prime powers of odd degree checks this condition without factoring the private part. This argument eliminates 1,130,859 of 1,130,882 rows. For the remaining 23 rows, elimination using pivots invertible in $\mathbb{Z}[1/2]$ gives full rank. Across all inputs the result holds even when given every listed alternative for free. An independent check also refines the private-numerator argument. Using the actual reduced denominators eliminates 1,130,875 enlarged rows. Each of the seven remaining systems has one row, whose reduced numerator is itself sufficient after previous constraints have forced the other coefficients to vanish. Thus the entire enlarged family admits private-numerator elimination. The cross-check also independently covered nine inputs at 72, 88 and 104 bits in three representative modes. [Sparse proof and self-tests](odd_certificate.py) · [Independent endpoint checks](odd-smith-selected.tsv)

## A size bound for newly generated odd powers

Now take a fresh integer relation $t^d-s^d=kN$ where $t,s$ may be signed, $k\ne0$, $d\ge3$ is odd, $N=pq$, $p<q$ are odd primes, and both $t,s$ are units modulo $N$. If $\gcd(t-s,N)$ is a proper factor then $|t-s|\ge p$. Fix $D=|t-s|$. The smallest possible positive absolute difference of the two $d$th powers is exactly
$$
G_d(D)=\lfloor D/2\rfloor^d+\lceil D/2\rceil^d.
$$
Indeed the derivative of $(x+D)^d-x^d$ has the sign of $|x+D|-|x|$, so its minimum on the integer lattice occurs at an integer nearest to $-D/2$. Since $G_d$ increases with $D$, a necessary condition for this gcd to split is $|k|\ge\lceil G_d(p)/N\rceil$. When $q\le4p$, the smallest odd integer greater than $\sqrt{N}/2$ supplies an input-only lower bound on $p$. For prime $d$, any factor $r$ with $d\nmid r-1$ must divide $t-s$ by the finite-field group order. When exactly one prime is forced this can strengthen the gap lower bound to $q$. When both are forced, taking this gcd always gives $N$.

For $d=3$ the public size-and-balance bound alone forces $|k|\ge1,547,437,690$ **on every one of the 132 final-panel inputs** for a one-row proper gcd. The strongest bound above using the certified labels gives a panel minimum of 5,499,953,103 among the eligible inputs. The bounds hold for all signed integer $t,s$ and all search widths. Multiple rows have a different effective multiplier and can split. For instance $2^3-143=-135$, $7^3-143=200$, and $(-135)200=(-30)^3$. The two rows together yield $\gcd(14+30,143)=11$. [All input widths and degrees](odd-geometry.tsv) · [Integer checks](odd_geometry.py) · [Constructive cube-collector experiment](cubic_native.md)

## Exhaustion of one-row solutions at every offset

We also checked whether any individual signed perfect-power right side exists, including ones yielding a root nontrivial at both factors. The size bound gives $1\le g=|t-s|<p$ for the entire search, hence $g$ is coprime to $N$ and divides $|k|$. Write $m=|k|/g$. Put $z=|t+s|$. The difference-of-powers identity gives the necessary and sufficient conditions
$$
\sum_{j=1,3,\ldots,d} {d\choose j} z^{d-j} g^{j-1}=2^{d-1}mN,\qquad z\equiv g \pmod 2,\quad z\ge0.
$$
For positive $g$ this polynomial strictly increases with $z$ on nonnegative integers. For either sign $w=\pm z$, recover $t=(w+g)/2$ and $s=(w-g)/2$. Negative multipliers follow by exchanging the two integers. We enumerate $g,m\ge1$ with $gm\le4096$, reject impossible residue classes, then invert the increasing polynomial with exact integer arithmetic. This calculation uses the size and balance promise. The program uses the published labels only to verify that promise.

| Degree | Gap and multiplier pairs over 132 inputs | Passed modular filters | Integer solutions |
|---|---:|---:|---:|
| 3 | 4,583,040 | 11,507 | 0 |
| 5 | 4,583,040 | 2,242 | 0 |
| 7 | 4,583,040 | 3,041 | 0 |

This exhausts **all signed integer offsets and all multipliers with $1\le |k|\le4096$** for the three stated degrees on this panel. The count across the three degrees is 13,749,120 candidate divisor pairs. A separate verifier tested images of the divided power difference in prime residue fields. Every candidate failed at least one prime test. The largest rejecting prime needed was 89 for cubes, 59 for fifth powers and 61 for seventh powers. These checks give a second exclusion using only small finite fields. [Independent modular verification](odd_offsets_check.md)

The zero counts exclude shortcuts that start with a single perfect-power value in this family. Joint dependencies among multiple nonpowers are a separate search, as the two-row example illustrates. [Scalar Rust enumerator with positive controls](odd_offsets.rs) · [Per-input totals](odd-offsets.tsv)

## An optimistic speed ceiling for an odd-root prepass

A unit cube root cannot split $N$ through comparison with 1 if both prime factors are 2 modulo 3, since each local cube map is injective. On the 132 measured 0.5.2 inputs, this rules out 33 numbers before considering any search cost. Give a proposed prepass instantaneous success on every eligible number and charge the existing measured complete factorization time only on the rest. Even in this idealization its speed ratio is at most **3.675× under the general hint and 3.672× under the balanced hint**. Allowing all three prime degrees 3, 5 and 7 still leaves 14 inputs ineligible and gives ceilings of **7.939× and 7.699×**. A free degree-11 supplement can lift the ceiling above ten. These are limits on this particular factoring strategy with the same fallback costs on the misses.

The calculation checks $d\mid p-1$ or $d\mid q-1$ for each allowed prime degree $d$ using the certified labels after factorization. It weights misses by the respective median baseline times. For a distribution uniform over invertible prime residue classes at each fixed modulus, the expected ineligible fraction for a finite collection of odd primes is $\prod_d((d-2)/(d-1))^2$ for two independently sampled prime residues. The measured ceilings use actual inputs and timings. [Eligibility, costs and limits](odd-coverage.tsv) · [Recompute from the paired raw observations](odd_coverage.py)

## Reproduction

Run these commands from the experiment directory. The two rank calculations use Python's standard library for replay. FLINT is only needed when regenerating the independent native determinant certificates. The sparse calculation takes the stored signed values and recomputes both native and enlarged ranks.

~~~sh
python3 -B odd_certificate.py --check
python3 -B odd_certificate.py odd-rows.tsv.gz --modes native rational > rank.tsv
cmp rank.tsv odd-rank.tsv
python3 -B odd_smith.py --verify odd-minors.jsonl.gz odd-rows.tsv.gz
rustc --edition=2021 -O --test odd_offsets.rs -o /tmp/odd-offset-controls
/tmp/odd-offset-controls
rustc --edition=2021 -O -C target-cpu=generic -C no-vectorize-loops -C no-vectorize-slp odd_offsets.rs -o /tmp/odd-offsets
/tmp/odd-offsets < ../tifa104/root_product-inputs.tsv > offsets.tsv
cmp offsets.tsv odd-offsets.tsv
python3 -B odd_geometry.py --check
python3 -B odd_geometry.py > geometry.tsv
cmp geometry.tsv odd-geometry.tsv
python3 -B odd_coverage.py > coverage.tsv
cmp coverage.tsv odd-coverage.tsv
~~~
