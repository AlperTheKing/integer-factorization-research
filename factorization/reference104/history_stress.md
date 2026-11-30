# Does a short factorization history help when source composition varies?

The frozen 16-answer selector lost to general TIFA on streams of independent queries with a 75% chance of equal-width prime factors. It took **1,174.194 µs** per product against **1,159.733 µs** for general TIFA. On a clustered source with the same 75% stationary share it took **1,211.306 µs** against **1,226.010 µs**. The latter is a **1.012×** point estimate, with a paired interval spanning parity. Across these three new sources, the data establish no general advantage over both fixed methods. [Complete results by width and source](history_stress-summary.tsv) · [Earlier test with stable and shifting sources](history_switch.md)

| Source | Equal-width products / total | General, µs | Sieve first, µs | Selector, µs | Faster fixed / selector, paired 95% interval |
|---|---:|---:|---:|---:|---|
| Independent, 75% balanced | 647 / 864 | **1,159.733** | 1,302.033 | 1,174.194 | 0.98769× (0.97773–0.99705) |
| Independent, 90% balanced | 766 / 864 | 1,305.857 | **1,291.059** | 1,303.587 | 0.99039× (0.96886–1.00424) |
| Clustered, stationary 75% balanced | 648 / 864 | 1,226.010 | 1,286.685 | **1,211.306** | 1.01214× (0.98712–1.03101) |

Each source has six streams at each of 96, 112 and 128 bits. A stronger hindsight comparator can use the better fixed method separately at each width within each source. Its times derived from the three width rows are 1,150.122, 1,261.768 and 1,215.083 µs, respectively. Relative to that comparator the clustered source's point estimate falls to **1.0031×**.

## Why independence matters

At a fixed width in an independent and identically distributed source, the selector's previous factor-size observations are independent of the new product. If the cost of each fixed arm depends only on the new input and fresh independent randomness, write $T_g,T_s$ for its two potential costs. If the history selects the sieve with probability $h$, expected solving cost before selector overhead is $(1-h)\mathbb E T_g+h\mathbb E T_s$, at least the smaller of the two fixed means. This holds at every query position, including a cold start. A clustered source can instead make a long run of balanced outputs predictive of the next product.

In the independent 75% panel the selector started the sieve on **75 balanced and 28 unbalanced products**. With clustering and almost exactly the same realized balanced count, it started the sieve on **277 balanced and 28 unbalanced products**. At 90% independent the counts were **386 and 47**. These count the actual factor sizes on switch decisions. The timing comparison above measures which choices repaid their cost. [Every input, method choice, factor and time](history_stress-calls.tsv.gz)

## Frozen design and verification

Each of the 54 streams contained 48 fresh products. The independent regimes used Bernoulli draws with probabilities 0.75 and 0.90 at each position. The clustered source started with its stationary balanced probability 0.75 and used a two-state Markov chain with transition probabilities $P(B\mid B)=0.95$ and $P(B\mid U)=0.15$. Each unbalanced state independently chose a smaller prime width uniformly from 20, 26 and 32 bits. Separate pseudorandom streams generated states, unbalanced sizes and candidate primes. Stream totals were free to vary. Both factors received PARI primality proofs. The panel was checked for overlap with earlier archived hexadecimal manifests. The input seeds, policies, statistic and stream-level resampling plan were recorded before native timing. [Freeze record](history_stress-freeze.json) · [Distinct products and prime pairs](history_stress-inputs.tsv)

Each native process received only the successive products and the chosen arm. It reset its history at the start of its stream. All three arms saw each stream three times on one thread. Each arm occupied each timing position once per stream across the three rotations. All six starting orders were used at every width and regime. The native timer includes choosing an arm, factoring, primality and product verification, and recording the completed result. It excludes process launch and transport. The analysis checks every returned pair, the route dictated by the prior 16 outcomes and the run order. All **23,328 calls** returned their certified factors without external fallback. Each row summarizes the mean of per-input medians. The intervals resample complete streams within each width, using 4,000 paired draws. The faster fixed reference is recomputed within every draw. Six streams per width and regime limit population-level precision. [Native policy and timing](history_switch_build.py) · [Measurement](history_stress.py) · [Analysis](history_stress_summary.py)

To reproduce the summary from the archived observations, run the first command in this folder. For a new timing run, use the build and grid from the original history experiment and a new output directory. The measurement script checks the policy and factoring libraries against the original freeze before timing.

~~~sh
python3 -B history_stress_summary.py .
for step in freeze measure; do
  python3 -B history_stress.py "$step" "$build" "$grid" "$libpari" "$out" || exit
done
python3 -B history_stress_summary.py "$out"
~~~
