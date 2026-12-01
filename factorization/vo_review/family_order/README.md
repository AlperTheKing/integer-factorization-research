# Choosing SIQS polynomial families at 200 bits

The stock VO208 trace on eight balanced inputs contains only 16 productive combinations of its independent square dependencies. Every one uses at least one relation from **each family visited on its input**. Across these runs, visiting complete families in the best possible order could remove just **286 of 158,481 polynomial visits (0.18%)**. The finite search admits prior knowledge of every future relation, free family switches and stopping partway through the last family. [All productive supports and optimality proofs](support/README.md)

| Choices allowed on the stock relations | Least total polynomial visits | Maximum stock / optimum |
|---|---:|---:|
| Reorder complete 256-sibling families | 158,195 | 1.002× |
| Choose and reorder whole 32-sibling blocks | 156,480 | 1.013× |
| Choose and reorder whole 8-sibling blocks | 111,161 | 1.426× |
| Choose polynomials individually | 22,414 | 7.071× |

The individual-polynomial count is the best physically possible with these stored relations and free perfect selection. Different families or additional relations can move this limit. Polynomial counts omit the cost of selecting candidates, transitioning between polynomials, assembling dependencies and doing arithmetic. [Input-level optima under both stopping conventions](support/optima.tsv) · [Earlier bound with additional relations in fixed order](../wide_residual/README.md)

## Can the promising families be recognized in advance?

For SIQS siblings sharing the same odd leading parameter and suitable discriminant, we construct an affine permutation modulo any fixed positive integer that identifies their complete residue distributions. A root-count score over complete periods therefore gives the same value to every sibling in a family. On the 622 observed families a second, exact rational bound places the largest possible change in the continuous mean of log|Q| between siblings below 8.935 × 10⁻⁸. The leading coefficient differs across families, where the real-size and local-prime scores can change. Finite sieve intervals can also have different yields. [Proof, hand examples and modular checks](local/README.md) · [SIQS polynomial and local-root selection in Maple, §2.3](https://www.cecm.sfu.ca/CAG/papers/NT2006.pdf)

A causal experiment paired adjacent complete families. After seeing 32 siblings of each, it selected the family with more full relations or matches to an exterior label known before either family. On 257 pairs with decisive early and later comparisons it chose the higher-yield continuation 137 times (53.3%). Charging both pilots, the weighted total rose from 21,907 to 22,006, with a descriptive whole-input interval for the change spanning −0.60% to +1.52%. The stock stopping point censors the last family in every trace and forces equality of full-solve endpoints for this paired reorder. [Frozen rule, 305 pair observations and exact endpoint check](prediction/README.md)

## Changing the family itself

A separate prospective comparison on 12 new balanced products changes the number of prime divisors used to construct the leading coefficient. Eight, nine and ten such primes provide up to 128, 256 and 512 sibling polynomials per family. Longer families pay for initialization less often but alter the factor-base primes and the polynomial values sampled. Everything in the three scalar VO builds other than this existing parameter is held fixed. The earlier msiqs-based study made the complementary change of caching per-prime inverses. The new experiment times that published Rust implementation, matched batch msiqs, balanced TIFA, Yamaquasi and VO on identical products at a common complete endpoint. [Frozen design and fresh inputs](protocol.md) · [Earlier Rust root-cache experiment](../../reference104/family_yield/README.md)

Across the 12 new 200-bit inputs, the scalar eight-prime VO family used 224,642 polynomials in total against 236,296 for nine primes and 242,457 for ten. With eight primes, 1,760 distinct families were initialized versus 929 and 480. Using shorter families reduced total polynomial work and increased initialization work. Average complete latency was **331.594, 338.087 and 343.941 ms**, respectively. Eight beat nine on 11 of the 12 inputs. The default-optimization nine-prime VO build reached **316.297 ms**. With two workers on one integer, the earlier Rust root-cache implementation was fastest among the four measured parallel providers at **193.749 ms**, compared with its own **345.016 ms** at one worker. [Complete one- and two-worker timings, memory and pinned policies](bench/README.md) · [Independent work counters](bench/work.tsv)

## Combining availability and order

On the same pre-existing eight traces we also supplied the true prime factors of every candidate for free and permitted any permutation of the families in each consecutive group of four. All 24 orders of the decisive quartet were checked per input. Total polynomial visits changed from 143,036 with full prime parities alone to **142,797** with perfect quartet ordering. Relative to 158,481 stock visits, the two changes together saved **9.896%**. The order minimizing the local prime penalty plus mean logarithmic size required 143,011. This experiment measures their combined effect directly. [Per-input order optima and independently verified gcd certificates](joint/README.md)

## Independent replication at three widths

On 18 further balanced products at 198, 200 and 206 bits, the eight-prime VO208 setting took **323.575 ms** against **331.082 ms** for nine primes under the same default-optimization build, a **2.27% reduction in complete time**. It finished sooner on 14 of 18 inputs. The nine/eight time ratio was 1.02320 (paired 95% interval 1.01595–1.03048). With automatic loop and SLP vectorization disabled, the means were 348.650 and 352.934 ms, a 1.21% time reduction. Both builds used the same wide bound. The one-worker Rust root-cache provider took 375.961 ms and used 20.47 MiB peak against 24.42 MiB for eight-prime VO. The 18-input study measured one worker per product. [Independent manifest, timing and memory](transfer/README.md)

## Splitting complete families between two workers

For each productive stock dependency we looked at every exterior label left with odd multiplicity on either side of a family partition. If both sides receive 45–55% of recorded polynomial visits, the per-input certified lower bounds range from **83 to 194** labels, even after choosing the dependency and the split. Explicit balanced assignments reach 259–304, compared with 359–448 under alternating families. These bounds quantify which labels need reconciliation under local same-label pairing. Network traffic and wall time depend on the implementation. [Spectral proof, checked integer certificates and feasible partitions](partition/README.md)
