# All sextic twists and an oracle for selecting them

On 144 balanced synthetic semiprimes, twelve independent nonsingular affine samples on curves $y^2=x^3+b$ yield **20.902 expected splits** at the fixed endpoints. An oracle allowed to pick the best twist separately at each hidden prime achieves **26.905 expected splits** with twelve tries. Both figures count any distinguishing endpoint, including cases in which the aggregate product gcd would saturate and need individual recovery. At 60 bits, the oracle yields 3.396 splits among 48 products. These are expectations obtained from exact counts of points; no curve-selection timing is assumed. [Original single-curve schedule and timings](../../cm_stage2/pilot/README.md) · [Exact per-input numerators and denominators](probabilities.tsv)

## Distribution over the hidden primes

Fix a prime $p>3$. Each affine pair $(x,y)$ determines $b=y^2-x^3$ and a marked point. Sampling a uniformly random pair conditional on $b\ne0$ weights a curve by its number of affine points. The excluded pairs are $(z^2,z^3)$ for $z\in\mathbb F_p$. Each sixth-power class of coefficients occurs equally many times among the nonzero coefficients. Scaling the coordinates by $(u^2,u^3)$ preserves every comparison of equal cubed abscissas and every identity-point test. Pool the affine histograms from one representative per class to obtain the conditional distribution. For a squarefree product, independent local samples are induced by one uniform pair modulo the product conditional on good reduction. Singular setup gcds are outside this conditioning. [Marked sampling law](../density/README.md)

At a split prime $p=1\bmod3$, use the Eisenstein ring $\mathcal O=\mathbb Z[\omega]$, $\omega^2+\omega+1=0$. All six norm-one units act over $\mathbb F_p$ on the ordinary curve. The endomorphism ring contains $\mathcal O$ and equals it by maximality. Let $\pi$ have norm $p$. Up to conjugation and reindexing, the six twists have Frobenius elements $\zeta\pi$ for the six units $\zeta$. Indeed changing $b$ scales coordinates by powers of a sixth root, and its Frobenius discrepancy runs through all sixth roots of unity as $b$ runs through the six classes. Choosing the conjugate prime changes all the ideals by conjugation, permuting the six units used in each comparison. Lenstra's module theorem identifies the group of rational points on each twist with $\mathcal O/(D)$, where $D=\zeta\pi-1$. [Lenstra, Theorem 1](https://pub.math.leidenuniv.nl/~lenstrahw/PUBLICATIONS/1996c/art.pdf) · [Gauss's six possible orders, Theorem 3.2](https://web.williams.edu/Mathematics/sjmiller/public_html/math/papers/Bias2014to2017v82.pdf)

Set $M=\operatorname{lcm}(1,\ldots,47)$ and $H=D/\gcd(D,M)$. Multiplication by $M$ sends uniform group points uniformly onto a module isomorphic to $\mathcal O/(H)$. For a giant $i=30k$, $1\le k\le20$, and a baby $j\in\{1,7,11,13\}$, equal cubed abscissas mean precisely $[i]Q=[u j]Q$ for at least one of the six units $u$. Finite abscissas with equal cubes differ by a cube root of unity and their ordinates agree up to sign. The two points at infinity case satisfies the same equivalence. Each individual condition is a kernel of size $\mathrm{Norm}(g)$ for $g=\gcd(H,i-u j)$. More explicitly this kernel consists of multiples of $H/g$ modulo $H$. Intersecting two such kernels replaces $g,g'$ by their gcd. This accepts arbitrary residual orders and handles noncyclic rational torsion.

Build the finite collection of these kernel divisors, include $1,H$, and close under gcd, identifying unit associates. For each $d$ in increasing norm order, the number of points whose *smallest containing kernel* in this collection is indexed by $d$ is

$$
 c_d=\mathrm{Norm}(d)-\sum_{e\mid d,\ e\ne d}c_e ,
$$

where the sum runs over the previously stored divisors in this collection. Every $Q$ belongs to a unique smallest kernel since all intersections are present. The cell marked by $d$ has a one at a comparison precisely when $d$ divides at least one of its six divisors $g$. Append a stage-one bit for $Q=O$. Each cell expands back to $c_d\mathrm{Norm}(D)/\mathrm{Norm}(H)$ full group points. Subtract one from the identity cell to count only *affine initial* points. At $p=2\bmod3$ the group is cyclic of order $p+1$, only the two signs act in an abscissa match, and the same computation uses integer gcds and integer kernel cardinalities. The two twists at these primes give identical histograms. [Inert-prime proof](../../cm_stage2/inert.md) · [Scalar Rust oracle](check.rs)

Let $A_p(m)$ count the affine samples with the full 81-bit mask $m$, and $T_p=\sum_m A_p(m)$. Use one class for a specified twist or pool the classes for uniform affine sampling. For distinct primes $p,q$ the exact probability of at least one distinguishing stage-one or stage-two gcd is

$$
 s=1-\frac{\sum_m A_p(m)A_q(m)}{T_pT_q}.
$$

Taking the largest $s$ over all pairs of local twists gives a secret-factor-aware bound for any coefficient selector followed by a *fresh uniform affine point on the selected local curves*. Even if the two twist choices are correlated by design, their averaged result cannot exceed that maximum when the points are independent across the two primes conditional on the classes. The uniform affine mixture satisfies that condition. A method selecting prescribed points or retaining only promising points as a function of their coordinates requires its own distribution. The calculation assumes every distinguishing endpoint is recoverable. Incidental arithmetic gcds, shared inter-curve work and altered endpoint schedules require separate accounting.

## Repeating probes

For independent probes with fixed success probability $s$, up to $k$ tries give $h=1-(1-s)^k$ and a mean of $h/s$ executed tries, or $k$ if $s=0$. The best-twist choice maximizes this success probability even when twist selection is adaptive after a failed fresh probe, since each subsequent conditional chance is bounded by the same maximum.

| Product width, 48 inputs each | Uniform, one probe | Uniform, twelve | Best local twists, one | Best local twists, twelve |
|---:|---:|---:|---:|---:|
| 48 | 3.567 | 15.093 | 13.828 | 19.147 |
| 56 | 0.467 | 3.361 | 1.381 | 4.363 |
| 60 | 0.414 | 2.448 | 2.126 | 3.396 |

For 99 of 144 inputs the oracle probability for one probe is below 1%. For 23 of the 48 inputs at 60 bits it is below 0.01%. Taking a power of the panel-average failure probability would hide this variation, so all repeats are computed separately for each input. [One, four and twelve attempts](summary.tsv)

## Cost necessary to outperform direct Edwards

Let $e_n$ be the median scalar Edwards extraction time on each input in the preceding four-pass experiment. Grant free twist selection and no cost on a hit beyond the work of that probe. The maximum remaining fallback cost saved by up to $k$ probes, relative to always calling Edwards, is $\sum_n e_n h_n$. The aggregate break-even budget per executed probe is $\sum_n e_n h_n/\sum_n(h_n/s_n)$. With twelve available probes over all 144 inputs, the budget is **111.4 ns** for uniform sampling and **147.7 ns** for oracle-selected twists. Giving all twelve probes zero time yields expected extraction speed ceilings of 1.121× and 1.156× respectively. [Reconstruction from original timing rows](summarize.py)

There is also an unlimited-budget result for this model. Suppose executing any fresh probe costs at least $c$ in conditional expectation given the history at a fixed input, and it succeeds with conditional probability at most $s$. Let $u$ be the eventual probability of success before fallback. Summing the success probabilities over executed probes shows the expected number of probes is at least $u/s$. The expected extraction cost is therefore at least $cu/s+(1-u)e_n\ge\min(c/s,e_n)$. With constant cost, independent points and freely selectable best twists, this is attained by choosing direct fallback or repeatedly probing until success. The bound covers arbitrary adaptive stopping with these cost and sampling assumptions. At $s=0$ only the fallback can succeed.

| Width | Maximum fixed probe cost for 2× overall extraction | Maximum for 10× | Maximum for 20× |
|---:|---:|---:|---:|
| 48 | 28.321 ns | 0.609 ns | 0.255 ns |
| 56 | 7.771 ns | 0.164 ns | 0.061 ns |
| 60 | 1.216 ns | 0.038 ns | 0.015 ns |
| All 144 | **3.477 ns** | **0.069 ns** | **0.029 ns** |

These thresholds solve $\sum_n\min(e_n,c/s_n)=\sum_n e_n/\text{target}$ with best local twists and an oracle choosing whether to try any probes on each input. They are relative to measured extraction times on the specified host. They do not establish a universal arithmetic lower bound. At an assumed cost of one microsecond per probe, even these two oracles give an overall ceiling of 1.073×. Common factor validation was excluded from all the modeled extraction times. [Cost thresholds](unlimited.tsv) · [Original timings and A4 checks](../../cm_stage2/pilot/README.md)

## Checks and reproducibility

The independent Rust check enumerates actual affine points using the chord-and-tangent group law, including every sixth-power coefficient class, across all primes from 5 through 503 and eight additional primes up to 10,009. Every cell in each histogram agrees exactly with the CM result. The check covered 404 twist representatives at 102 primes and 210,244 affine initial points. All 144 labeled panel products then passed product, primality and distribution checks. The output records the exact integer numerators and denominators as well as decimal probabilities. These are distribution calculations using the known labels. They do not implement a factor finder. [Independent enumerator](verify.rs) · [Original labels](../../octahedral/wide/labels.tsv)

~~~sh
rustc --edition=2024 -O -C overflow-checks=yes -D warnings check.rs -o /tmp/cm-alltwists-check
/tmp/cm-alltwists-check --verify
/tmp/cm-alltwists-check --local 73
/tmp/cm-alltwists-check ../../octahedral/wide/labels.tsv > /tmp/cm-probabilities.tsv
cmp /tmp/cm-probabilities.tsv probabilities.tsv
python3 summarize.py
python3 summarize.py --unlimited
~~~
