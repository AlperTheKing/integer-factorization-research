# Exact reach of multiplier-based square searches

On 330 independently labeled ordinary balanced semiprimes of 72–104 bits, any **fixed** schedule with multipliers k≤65,535 and at most 65,536 total consecutive raw search positions across them can split at most 80 inputs. This optimum allows the schedule to be selected in hindsight from the complete corpus. Optimizing for saved time separately, free solutions on every hit and unchanged input-specific MPQS times on misses give at most 1.10055× on this pooled sample. Giving the search a different, perfectly predicted multiplier on every input for free raises this ceiling to 1.33024×. These are finite results for the offset budget and fallback model. A modular sieve can process more raw positions in the same time. [Optimal schedules and weighted ceilings](../results/hyper104-coverage-opt.tsv) · [Per-input census](../results/hyper104-coverage.tsv)

## Exhausting all relevant factor representations

Write N=pq for two distinct odd primes larger than the multiplier. At a square hit, (a−b)(a+b)=4kN. Both a and b have the same parity, so (a−b)/2 and (a+b)/2 are integers of product kN. A proper gcd occurs precisely when these two factors separate p and q. Thus for some positive r,s with rs=k we have a=rp+sq and b=|rp−sq|. This includes both assignments, common divisors of r and s, and multipliers divisible by squares. Grouping both primes together yields a trivial gcd. Square filtering preserves every proper hit from this list. Lawrence's multiplier idea and Lehman's structured bounds long predate this experiment. Hart uses a ceiling square near a varying multiple, and Hittmeir analyzes the modular sieve on the same linear form. [Hart, §§2–4](https://doi.org/10.1017/S1446788712000146) · [Hittmeir, §§3–4](https://arxiv.org/html/2205.10074) · [Hittmeir on Lawrence and Lehman](https://arxiv.org/abs/2006.16729)

The zero-based offset is e=rp+sq−⌈2√(kN)⌉=⌊(√(rp)−√(sq))²⌋. For each smaller coefficient s≤√K enumerate both prime assignments, with the other coefficient r ranging from s through ⌊K/s⌋. For X=rp, Y=sq and Y≥L, the condition e<L is equivalent to (X−Y−L)²<4YL. Hence X must lie in the inclusive integer interval centered at Y+L with radius ⌊√(4YL−1)⌋. Intersect it with the multiples of p in the allowed coefficient range. When Y<L the lower limit is simply positive X. This enumerates all successful offsets under the cap without scanning the multipliers. For Hart's k=480i, 1≤i≤4,096, additionally require a=2⌈√(kN)⌉. In this domain ⌈√(kN)⌉²−kN<N, so the square test agrees with Hart's reduction modulo N. [Implementation and brute-force check](coverage.py)

The smallest offset over all k≤K can also be found without an a priori radius. For p<q and r≥s the assignment rp+sq is at least as favorable as sp+rq. At fixed s the real excess decreases up to r=sq/p and increases thereafter. Checking the nearest two integers clipped to the admissible coefficient interval therefore suffices to attain the minimum. The code verified every hit on 105 small square-search rectangles by enumerating the actual squares and gcds. It independently matched the chosen multiplier, offset and existence of a proper divisor on all 4,356 native search/input cells, including YAFU's k=1 search and Hart's convention. [Live results](../results/hyper104-coverage-live.tsv)

## What a multiplier schedule can cover

| Search | Earlier ordinary /198 | New ordinary /132 | Close /132 | Near rational /132 |
|---|---:|---:|---:|---:|
| k=1, 65,536 raw positions | 1 | 0 | 132 | 0 |
| Sixteen small multipliers, 4,096 positions each | 1 | 0 | 104 | 78 |
| Hart, 4,096 multiples of 480 | 1 | 0 | 15 | 15 |
| Log-density allocation, K=255 and 65,536 positions | 2 | 0 | 90 | 90 |
| Per-input best full rectangle with K·L≤65,536 | 2 | 0 | 132 | 99 |
| Per-input free choice of k≤65,535 and L=65,536 | 95 | 69 | 132 | 132 |

The first four schedules make their choices without the hidden factors. The final two rows use the labels to compute exact opportunities in retrospect. The close and near-rational panels were constructed around specified ratios and offsets. The ordinary panels impose only factor and product widths. [Full count by width and schedule](../results/hyper104-coverage-summary.tsv) · [Panel construction](protocol.md)

The log-density schedule uses the exact identity Δ=4√(kN) sinh²((log(q/p)−log(r/s))/4), where e=⌊Δ⌋. Each reduced ratio center contributes a log-ratio interval of half-width 4 asinh(√L/(2(kN)^(1/4))). In a uniform log-ratio model with small, disjoint intervals, total coverage is proportional to the sum over k of mₖ·k⁻¹ᐟ⁴·√Lₖ, where mₖ counts primitive ratio centers in [1,4] with half-weight at the endpoints. Cauchy–Schwarz gives continuous allocation proportional to mₖ²/√k. For the measured schedules we assigned integer slots greedily by the marginal increments in this concave model. The underlying square identities are classical, and the model ignores interval overlaps and the actual density of the two sampled primes. [Allocated counts](../results/hyper104-coverage-plans.tsv)

## Exact optimization on ordinary inputs

For each multiplier with a hit, consider only prefix lengths ending at a new hit. Every shorter or longer position count with the same hits is dominated by the cheapest such prefix. Build the bipartite graph linking each input to its feasible multipliers; every connected input component had size at most two across the 330 ordinary products. Dynamic programming enumerates possible covered input subsets within each component with their minimum costs. A second knapsack combines components under a fixed total position budget. The time-weighted version uses twice each input's six-sample median in nanoseconds as integer reward. This gives exact optima for the fixed schedules under this cost accounting.

At 65,536 slots a hindsight schedule tailored to the 198 older products could cover 51 of them, and one tailored to the 132 new products could cover 44 of those. Each selected minimum-cost maximizer obtained zero hits on the other panel. A single pooled schedule could achieve 80 in total. Only 941 multipliers achieved any hit in this finite window, and none hit more than two ordinary inputs. Maximizing the saved direct time with zero-cost hits on the separate panels gave ceilings of 1.10416× and 1.17295×. Each panel retains the original classical-scored MPQS measurements from its own timing run. [Exact optimizer and witness plans](coverage_opt.py) · [Results](../results/hyper104-coverage-opt.tsv)

Even when k is chosen separately and perfectly for each input, more offsets are needed before enough of the expensive inputs become reachable. At k≤65,535 a common allowance of at least 30,476,539 raw positions per chosen multiplier is necessary for the free-answer model to reach 10×, or 64,430,553 for 20×. At k≤1,048,575 the corresponding necessary allowances are 505,863 and 1,516,021. These thresholds are exact weighted quantiles of the minimum offsets and describe this sample with its original measured fallback costs. They grant the full multiplier selection and search for free. [Necessary radii across five multiplier limits](../results/hyper104-coverage-radius.tsv)

## Reproduction

From the hyper104 directory, use the archived certified manifests and full-service measurements.

```sh
a=../results/lp104-inputs.tsv
b=../results/hyper104-inputs.tsv
old=../results/lp104-multiplier.tsv
new=../results/hyper104-bench.tsv
python3 -B coverage.py check
python3 -B coverage.py census "$a" "$b" --plans /tmp/hyper104-plans.tsv > /tmp/hyper104-census.tsv
python3 -B coverage.py summary /tmp/hyper104-census.tsv
python3 -B coverage.py live /tmp/hyper104-census.tsv "$new"
python3 -B coverage_opt.py "$a" "$b" --timings "$old" "$new"
python3 -B coverage_radius.py "$a" "$b" "$old" "$new"
```
