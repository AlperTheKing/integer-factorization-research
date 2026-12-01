# From a missed sieve position to the time of a factorization

A missed one-large-prime relation can contribute immediately, gain a partner much later, or remain unusable throughout the run. The following counts distinguish those outcomes for a fixed input and a fixed chronological set of polynomial positions. Each accepted full relation has no exterior prime. Each accepted partial has one exterior prime with odd exponent. This is the single-large-prime regime. Other exterior square classes require a different matrix.

## What the byte gate measures

For a nonzero polynomial value, the logarithm of its absolute value is the sum of logarithms of its prime factors counted with multiplicity. A log sieve that credits each distinct prime once gives a different quantity. Rounded weights, omitted small prime powers and a position-dependent polynomial norm further affect the conversion from a byte to an eligible cofactor. Pomerance, Smith and Tuler described prime-power scoring, the tolerance for small omitted terms, and the need for matching large primes. Alford and Pomerance showed how SIQS shares polynomial initialization and discussed the trade-off between initialization and relation yield. Boender and te Riele measured large-prime matching and modeled complete search cost. [Pomerance, Smith and Tuler, pp. 391–392](https://math.dartmouth.edu/~carlp/pipeline.pdf#page=5) · [Alford and Pomerance](https://math.dartmouth.edu/~carlp/implementing.pdf) · [Boender and te Riele, §§5–7](https://ir.cwi.nl/pub/1367/1367D.pdf)

For VO208, three separate questions arise at a coordinate. Does the exact factor-base residual satisfy the full/one-large-prime admission rule? Does the original high bit select it and does it survive the physical cap of 255 candidates per polynomial? Does the remaining evaluator actually store it? Each conditional denominator matters. A candidate selected by an alternative threshold can displace an original candidate at a cap. Comparing the post-cap sets directly preserves this effect. Comparing the ideal set of all eligible coordinates with the original is a retrospective availability calculation.

## Exact dimension before the factor-base columns

Fix a prefix of positions and a set of eligible rows within it. Let $F$ be the full count, $m_\ell$ the number of partials with exterior label $\ell$, and $L=\{\ell:m_\ell>0\}$. The dimension of the binary vector space of row combinations that cancel **all exterior primes** is

$$
J=F+\sum_{\ell\in L}(m_\ell-1)=\#\mathrm{rows}-|L|.
$$

In the exterior-parity matrix each partial has one nonzero entry, in its own label's column. The occupied columns have disjoint supports and are independent. Each full row gives a free coordinate, and each occupied label requires one parity equation. This calculation also explains why $m$ equal labels allow $m-1$ independent ways of combining the rows, even though there are (m$m-1$/2) unordered pairs. Multiplicity in these counts always refers to distinct physical row records.

Let $R\subseteq T$ be the original and enriched row sets on the same prefix, let $a=|T\setminus R|$, and let $D=L_T\setminus L_R$. Then

$$
J(T)-J(R)=a-|D|.
$$

If a common continuation $C$ of disjoint rows is appended to both sets, the increase in this difference is **exactly** $|D\cap L_C|$. This follows by counting the new labels of (T\cup C) relative to (R\cup C). Each of the previously unmatched labels can increase the difference once, at its first common occurrence. These two identities allow a sparse diagnostic to distinguish immediate gains from later matches on a recorded original trajectory. An alternative run can stop earlier or encounter different polynomials.

For the full parity problem, let $E$ map a combination to its exterior parities and let $H$ map it to the sign and all factor-base parities. Then the full square-dependency dimension is

$$
d=J-\operatorname{rank}(H|_{\ker E}).
$$

Embedding the original row coordinates in the enriched set gives $0\le d(T)-d(R)\le a-|D|$. In particular, if the exterior dimension does not increase, the inserted rows cannot produce a new dependency in that prefix. Even when it increases, additional factor-base constraints can absorb the whole gain. A square dependency can also yield a trivial gcd. Claims about an earlier factor require a productive dependency in physical order.

## What the existing archives establish

The earlier signed msiqs study tested 6,029,312 positions from the first 16 polynomials on each of 12 inputs. Grouping its archived eligible rows by input and by exterior label gives the following totals. The native column applies both of that study's native gates. The all column admits all algebraically eligible rows. Each dimension was calculated separately for each input and then summed. [Eligible rows and variant membership](../../reference104/sieve_norm/theory_rows.tsv.gz) · [Oracle and original gate definitions](../../reference104/sieve_norm/theory.md)

| Bits | Native rows | All rows | Native $J$ | All $J$ |
|---:|---:|---:|---:|---:|
| 144 | 99 | 149 | 33 | 36 |
| 168 | 95 | 129 | 16 | 16 |
| 192 | 43 | 61 | 5 | 5 |

Of the 102 additional rows, 99 had an exterior label that occurred only once in the enlarged prefix of its input. None of those 99 can appear in a square dependency confined to its observed prefix. The other three were full rows at zero-based polynomial indices 4, 5, and 14 of the 144-bit sample. This gives at most three additional independent square dependencies in those 12 prefixes. At 168 and 192 bits the two prefix dependency spaces are identical under the natural embedding. The archive lacks later exterior-label matches for these missing rows. The separate scout describes a small-prime shared table and prime-square lifts, with their initialization and lookup costs. [Physical sample and earlier prime-power proposal](../../reference104/sieve_norm/scout.md)

The earlier TIFA interval experiment has coefficients, signed rows, physical order and verified witnesses. It computed the earliest productive half for its specified eligibility rule and trajectory. With those halves supplied in advance and almost all per-row work removed, eight 120-bit cases still needed 264.076 µs for the measured setup, fills and A4 checks against 1,359.469 µs for the complete matched control. This supplies a 5.148× optimistic ratio for that particular native path and rule. A separate two-large-prime archive records times of admitted rows and gaps between them. Gaps identify previously evaluated and rejected positions only to the extent that its capture stored their fields. [Interval prefix timings](../../reference104/mirror_interval/prefix.md) · [How the prefix was verified](../../reference104/mirror_interval/wide.md) · [Two-large-prime capture format](../../reference104/two_lp/capture.md)

The published VO208 wide work file contains final counters. The certificate study archives a digest of each ordered accepted relation stream. Neither artifact records the labels and complete parity vectors of all high-bit misses. The VO128 recheck stores one rescued witness per input and class totals. These data alone cannot determine the earliest productive VO208 prefix after admitting missing positions. A productive witness drawn from sampled polynomials gives an upper bound on the earliest position on that fixed full trajectory. A sparse sample with no witness gives no corresponding lower bound because an unsampled interval can contain one. [Wide work counters](../measure/gate_work.tsv) · [Per-stream counts and digests](../certificate/in_engine/work.tsv) · [Smaller-engine recheck](../recheck/README.md)

## Following missing partials through each full original trajectory

The new capture includes each of the 13,332 relations stored by the eight original VO208 runs, in physical order. We compared that complete label history with the eligible coordinates in the 64 sampled polynomials. Inserting a missing sampled row enriches a fixed trajectory. Polynomial choices and the original stopping point are held fixed. We kept coordinates through the last stored row of each input and checked all observed stored coordinates, labels and status bits against the complete stream. [Complete original relation labels](capture/stored.tsv.gz) · [Independently classified sampled positions](truth/eligible.tsv.gz)

| Rows inserted from sampled polynomials | Inserted | Full | Partials with a stock partner anywhere | Distinct labels absent from complete stock | Added $J$, sampled polynomials only | Added $J$, all stock polynomials |
|---|---:|---:|---:|---:|---:|---:|
| Eligible but outside the capped front-end selection | 100 | 3 | 26 | 71 | 4 | 29 |
| All eligible but unstored rows | 111 | 3 | 32 | 76 | 4 | 35 |

In both cases, every inserted partial with an exterior label absent from the complete stock stream was its label's only occurrence among the insertions to that input. Such a row cannot enter an even exterior-parity combination on this augmented trajectory. The extra 25 or 31 dimensions beyond the sampled-only calculation come from partners in the other stock polynomials. The sum of the terminal stock dimensions was 3,891. When all 111 sampled rows are inserted, the augmented stream reaches each respective original terminal $J$ one to ten polynomial indices earlier. A different dependency space can yield a factor before or after reaching that scalar count. The archived first-equality positions therefore measure a count threshold alone. The eight sampled polynomials per input leave additional unsampled losses unclassified. [Input-level results](tails.tsv) · [Counting script](tails.py)

## Time accounting

For a comparison following the same polynomial sequence, suppose the original method finishes on polynomial $P_0$, the new method on $P_1\le P_0$. Let $U_0,U_1$ include setup, final reconstruction and factor checks. Write $c_{0j},c_{1j}$ for the processing actually charged to polynomial $j$, including any work to select and verify relations. Attribute the terminal partial polynomial its actual cost. The break-even condition is exactly

$$
\sum_{j=P_1+1}^{P_0} c_{0j}
> (U_1-U_0)+\sum_{j=1}^{P_1}(c_{1j}-c_{0j}).
$$

The left side is the cost of the suffix avoided. The right side charges the change in setup and in work on the shared prefix. The previous VO208 200-bit ablation illustrates the sign of this inequality. The bypass needed about 2% fewer polynomials on eight generated inputs and took 444.38 ms on average against 316.23 ms for the original. Its count of survivors increased from 273,450 to 1,003,247. A constant-time oracle selecting previously missed rows changes both sides of the inequality and does not predict this measured difference. [Wide-engine timings and counters](../measure/gate_summary.tsv)

If an exhaustive chronological rank calculation identifies the first possible productive polynomial $P_*$ and a particular implementation must spend at least $b_j$ per fill through that polynomial plus a fixed $U_{\min}$, then its best possible speedup over time $T_0$ is bounded by $T_0/(U_{\min}+\sum_{j\le P_*} b_j)$. The domain fixes the family order, admissible rows, fill granularity and compulsory operations. Measuring eligible-row counts or $J$ on a sample does not establish these prerequisites.
