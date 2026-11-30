# Choosing the prime factors of a SIQS family coefficient

A selected odd prime contributes one root to the normalized SIQS polynomial at every prime power. The same split prime contributes two roots when it is absent from the leading coefficient. This gives an explicit penalty for each selected prime, largest for small primes. On 20 earlier synthetic streams, the highest-scored quarter of complete nonterminal families produced 4,220 fully smooth relations; the lowest-scored quarter produced 4,209 at identical exposure. There was no consistent smooth-row advantage across inputs. [Raw family measurements](theory_families.tsv) · [Within-input comparisons](theory_comparison.tsv)

## The local contribution

Let K=kN, d∈{1,2}, and let A be a squarefree product of distinct odd unramified split factor-base primes. Native signed relations are formed from u=dAx+B and dA·Q(x)=u²−K, where Q(x)=dAx²+2Bx+C and C=(B²−K)/(dA) is integral. The native target and parity choice fix d within a modulus. The selected primes divide neither k nor N. The 2-adic distribution of Q can depend on d and K; it does not change which odd primes divide A, and the score below compares families at fixed d and K. [Native geometry](../mainline_moment/native.md)

If p is a split odd prime outside A and p∤K, the invertible affine map x↦dAx+B reduces the root condition to u²≡K modulo pʲ. There are two simple roots for every j≥1. If p divides A, then Q modulo p is linear with slope 2B≠0, so its unique root lifts uniquely to every pʲ. For a uniformly distributed residue, writing V for the valuation gives Pr[V≥j]=c/pʲ with c=1 or 2. Therefore E[V]=c/(p−1). For 0<t<1 the exact moment of the small-prime part is E[pᵗⱽ]=1+c(pᵗ−1)/(p−pᵗ). This statement is exact for p-adic uniform input. It does not assert independent smoothness events on a finite sieve interval.

Relative to choosing other split primes, selecting p in A therefore loses log(p)/(p−1) units of expected small-prime log mass. In a t-moment comparison its additive log penalty is

$$
w_t(p)=\log\!\left(1+\frac{p^t-1}{p-1}\right).
$$

At t→0, wₜ(p)/t tends to log(p)/(p−1). At fixed q and product A, the expected-log loss is smallest for equal real prime sizes. To see this, write z=log p and f(z)=z/(exp(z)−1). The sign of f″ is the sign of (z−2)exp(z)+z+2, which is positive for z>0 because this function and its first derivative vanish at zero and its second derivative is z exp(z)>0. Jensen's inequality gives the claim. The native root-centered prime pools already favor balanced choices. The final fitted prime can still differ across candidates.

The obligatory factor dA is known when a relation is reconstructed. At a fixed size of A it contributes the same log size across proposals. Awarding log p again for p|A while modeling the size of Q counts that known factor twice.

## Real size and a prospective score

Set a=dAM/√|K|, σ=sign(K), and approximate B/(dAM) by zero on the scaled interval. For y=x/M, the normalized quotient divided by M√|K| is then ay²−σ/a. At t=1/4 its centered inverse moment is

$$
H_\sigma(a)=a^{t-1}\int_0^a |v^2-\sigma|^{-t}\,dv.
$$

With actual B the exact scaled expression is a(y+B/(dAM))²−σ/a. Across these tapes the observed displacement magnitude never exceeded 0.000213. The continuum quantity and the p-adic factors are individually specified; modeling complete smoothness by their product is a heuristic.

For candidates with the same q, d, K and interval, maximize log Hσ(a)−Σₚ∣A wₜ(p) among unused valid families. A cheap implementation precomputes each prime's weight and tabulates the smooth one-dimensional archimedean function over the legal envelope. A simpler expected-log version minimizes the mean log norm plus Σₚ∣A log(p)/(p−1). Keep the number of proposals fixed against a control that selects by fit alone. All native bound checks and unique-family checks continue to apply.

The archive already contains the t=1/4 optimizer and its proof. The optimum a is 1.555366 for positive K and 2.680781 for negative K. Relative to the standard minimax reference a=√2, the gains in the real moment alone are 1.00230 and 1.03111. The signed solver already uses these optimized scales from 132 through 192 bits. Its recorded ratio A/A_standard has median 1.09971 over 399 positive families and 1.89619 over 112 negative families. The ordinary positive 198–206-bit branch retains a=√2. No measured performance advantage follows by reapplying an existing scale. [Existing quarter-moment derivation](../wider_sign/moment.md) · [Actual target construction](../mainline_moment/native_geometry.h)

## Relation quality and family length

For a selected p, the full relation has exponent 1+V and that exponent is odd with probability p/(p+1). For an unselected split p the odd-parity probability is 2/(p+1). Thus in one family the q selected prime columns are nearly simultaneous ones. Their common contribution cancels in any same-family pair. Across 181,004 accepted relations, all q selected columns had odd exponents on 166,379 rows (91.9%). The coordinate-uniform model, weighted by each family's count of qualifying rows, predicts 97.6% before conditioning on admission. The difference matters because successful smooth rows have more prime factors than arbitrary coordinates. It also shows why per-prime valuations alone do not predict dependency rank. [Exact signed relation archive](../two_lp/capture.md) · [Per-family parity ledger](theory_families.tsv)

Reducing q at a fixed target permits larger individual primes and a smaller total penalty. It also halves the number 2^(q−1) of polynomials per complete family on each one-step decrease. Wider prime supports, family initialization and the accumulated distribution of repeated large-prime labels can all change. On three disjoint actually emitted serial QA streams at 198, 202 and 206 bits, the average of the per-input local moment ratios to q=9 was **1.0560, 1.0489, 1.0335, 1.0000 and 0.9292** for q=6 through 10. The 0.68% local-model increment from q=7 to q=6 must compete with twice as many family setups per polynomial count. These numbers are local moments, without a fitted conversion to elapsed time. [Per-input q scores](theory_q.tsv) · [Actual checked family choices](native-families.json.gz)

## Matched exposure on the earlier traces

The earlier signed 2LP traces contain 511 families and 81,082 polynomials. Excluding the last family of every input leaves 491 complete nonterminal families. Within each input, rank these by the fixed combined score and compare the top and bottom floor(n/4) families. This gives 116 families and 18,816 polynomials on each side. Each high-scored family is compared only within the same modulus and q. The predicted median within-input high/low score ratio is 1.01288. The combined and local-only rankings select the same top and bottom groups on these data.

| Observed native outcome | High score | Low score | High / low | Inputs favoring high, out of 20 |
|---|---:|---:|---:|---:|
| Fully smooth rows | 4,220 | 4,209 | 1.0026 | 9 |
| One outside prime | 24,888 | 24,618 | 1.0110 | 11 |
| Two outside primes | 12,692 | 12,787 | 0.9926 | 10 |
| Native-order smooth rows plus repeat single-prime matches | 7,494 | 7,218 | 1.0382 | 11 |

Repeat matching here uses the whole preceding stream. Later families have more previous anchors, and the top/bottom grouping is observational. Reordering would change partner availability. These counts cannot establish a 3.8% speedup, a change in first productive dependency or the yield on a newly selected family's unobserved polynomials.

Alford and Pomerance developed SIQS family reuse. Carrier and Wagstaff describe hypercube families with two large primes. Murphy and Brent discussed polynomial size and prime-root properties in smoothness prediction. The native chooser samples a root-centered window, fits the last prime and uses family history; its structured candidate generation also addresses prime overlap. The contribution tested here is the exact one-root versus two-root penalty for ranking the actual quotient families and its comparison against archived generated inputs. Priority for a new general factoring technique is unestablished. [Alford and Pomerance](https://math.dartmouth.edu/~carlp/implementing.pdf) · [Carrier and Wagstaff](https://www.cerias.purdue.edu/apps/reports_and_papers/view/1906) · [Murphy and Brent](https://maths-people.anu.edu.au/brent/pub/pub178.html) · [Native chooser source](https://github.com/danaj/msiqs/blob/9aae19efead320e4848464997c29c5fea3baaef4/siqs_choose_inc.c)

Run `python3 theory_family.py --native-families native-families.json.gz` for the modular and quadrature checks and current q comparison. Supplying `--polys` with the full polynomial ledger from the archived native 2LP capture regenerates the earlier signed family-level observations.
