# Which multiplier tests can detect a factor?

Across two disjoint panels of 256 balanced semiprimes at each width, we tested the first admissible square comparison for each multiplier up to 8,192. An input-independent list of 512 multipliers, selected using separate odd integer pairs, returned a split on 511 of the 512 products at 32 bits and 460 at 40 bits. The consecutive multipliers 1 through 512 gave 476 and 189. At 32 bits the two lists used 11,342 and 90,402 square queries respectively, charging the full cap on every miss. The resulting **7.97× difference is a count of queries**. A complete time comparison includes computing their positions, validating the factors and completing the misses. [Protocol](protocol.md) · [Ordered tables](menus.tsv) · [Complete timing comparison](../bench/README.md)

| Bits | Hits with 128 queries, sequential / greedy | Hits with 512 queries, sequential / greedy | Mean queries before exit at cap 512, sequential / greedy | Maximum hits even with all 8,192 first queries |
|---:|---:|---:|---:|---:|
| 32 | 235 / 510 | 476 / 511 | 176.57 / 22.15 | 512 |
| 40 | 55 / 309 | 189 / 460 | 411.89 / 143.64 | 501 |
| 48 | 17 / 76 | 46 / 204 | 486.38 / 389.38 | 353 |
| 56 | 4 / 15 | 10 / 37 | 506.38 / 486.29 | 105 |
| 60 | 0 / 6 | 8 / 11 | 509.39 / 504.30 | 53 |

Each denominator is 512. The last column enumerates every permitted multiplier independently on every input. Its upper bound therefore applies even if a policy could see the factors and choose different multipliers on each input. At 60 bits, adding comparisons two through four for every multiplier raises that union from 53 to 106. A fixed greedy list of 512 tests selected from this larger pool hit 14. [Per-panel values and certificates](results.tsv) · [Early-exit counts](prefix.tsv)

A prospectively held-out follow-up examined public product-size strata and the empirical greedy method trained on actual balanced semiprimes. At 40 bits with four strata and 512 queries, the matched prime-trained reference found 1,995 of 2,048 splits in 109.10 queries per input versus 1,989 in 110.11 for surrogate training. [Four-bin and residue comparison](strata-protocol.md) · [Matched prior-art control](prime-training.md)

## Exact detection incidence

For odd distinct primes $p,q$ and $1\le k<\min(p,q)$, a nontrivial difference of squares $x^2-4kpq=y^2$ gives positive integer factors $(x-y)/2,(x+y)/2$ of $kpq$. A proper gcd with $pq$ occurs exactly when the two primes are assigned to different factors. Thus the complete set of successful sums consists of $ap+bq$ and $aq+bp$ for $ab=k$. The minimum among those satisfying the schedule's parity rule is the exact first successful admissible sum, with no height restriction. Both assignments and shared divisors of $a,b$ are included. This handles odd $x$ when $k$ is even. At even $k$ we require odd $x$, deliberately omitting even sums whose two integer factors are both even. This is valid for comparison with the specified schedule. At odd $k$, the square-residue test already enforces even $x$.

For each known factor split write its terms as $U,V$, with $x=U+V$ and $d=|U-V|$. Let $g_j$ be the distance from $x$ to its $j$-th preceding admissible integer, ignoring the lower cutoff. A small residue table computes these distances using $kN\bmod64$ and $x\bmod256$. The hit lies in the first $j$ comparisons exactly when

$$
x-g_j<2\sqrt{kN}
\quad\Longleftrightarrow\quad
d^2<g_j(2x-g_j)
$$

when $g_j<x$. For $g_j\ge x$ it is automatically in the prefix. Strict inequality is needed because an integer square root at the boundary is itself a tested position. Intersecting these predicates for successive $j$ gives the exact rank. The enumerator keeps every such hit in the first four positions, including multiple hits at a multiplier. All calculations use integers.

There is a simple valid pruning rule for these five widths. Write $b\ge a$, $p\le q<2p$ and $p\ge32768$. If $b\ge4a$, the lower of the two possible heights above $2\sqrt{kN}$ is

$$
(\sqrt{bp}-\sqrt{aq})^2\ge32768a(2-\sqrt2)^2>1024 .
$$

An admitted residue returns every 256 positions, so its fourth preceding admitted position is at most 1,024 positions away. This whole split can be omitted for ranks 1 through 4. The program checks the unpruned formula against direct integer square roots and actual gcds on 262 pairs of small primes. It also verifies every one of the 32,768 possible queries by direct modulus-only extraction on each of 20 cases across the main panels. [Rust verifier](check.rs)

The known factor-width interval also yields a conservative per-input threshold that can skip impossible multipliers before computing their square roots. [Known-width filter and independent confirmation](geometry.md)

## Public selection and hindsight limits

Empirical multiplier lists and greedy marginal coverage in Hart factoring have prior implementations. This experiment measures the stated surrogate training law, residue rule, witness incidence and held-out performance. [Neumann’s generator](https://github.com/TilmanNeumann/java-math-library/blob/master/src/test/java/de/tilman_neumann/jml/factor/hart/HartMultiplierChainGenerator.java) · [Harich’s training implementation](https://github.com/ThiloHarich/factoring/blob/master/src/main/java/factoring/hart/test/HartTraining.java)

At each width generate 2,048 odd integer pairs under the frozen distribution. Treat the two integers as indivisible labels and predict the incidence of their split by the formula above. No held-out prime factors enter this table generation. Greedy maximum coverage chooses the column hitting the most as-yet-uncovered model pairs. Score ties use the lowest multiplier and then the lowest admitted position. After the entire model is covered, the remaining list takes unused columns in this same fixed order. The alternative column ranking in the data simply sorts the individual hit counts before looking at overlap. Sampling primes for the two held-out panels uses trial-division verification. A fixed N corresponds to a single input and is never resampled inside a comparison.

For a finite test panel let $S_c$ denote the actual cases covered by column $c$. For any integer weights $0\le w_i\le t$ and any set of at most $B$ columns,

$$
\#\bigcup_c S_c\le\left\lfloor
\frac{\sum_i(t-w_i)+\text{sum of the largest }B\text{ values of }\sum_{i\in S_c}w_i}{t}
\right\rfloor .
$$

Indeed each covered case contributes $t-w_i$ once and $w_i$ at least once. The code updates weights by a subgradient step with $t=1024$, and keeps the lowest rigorously rounded bound encountered along with the all-column union bound. An actual in-sample greedy solution gives the lower certificate. No convergence assumption enters the upper certificate. At 40 bits with 128 first-position queries the separately optimal numbers lie in [241,243] and [233,236] of 256. At 48 bits they are exactly 139 and 143. Once the budget exceeds the number of eligible test cases, taking a different witness column for each eligible case attains the full union; this explains several tight hindsight bounds in a finite panel of 256 cases. Hindsight menus serve only as diagnostics.

The five first-position deployment lists require 512 unsigned 16-bit multiplier values each, or 5,120 bytes in total. The 128-query list is a prefix. In three local fresh-process runs, generation of all five lists took median 0.499 s with peak resident memory 5.92 MiB. The full finite certificate experiment took median 1.315 s and 7.42 MiB on the same shared host. These are offline costs including the program's process startup. The held-out counts need no measured timing information. The text export is larger than the binary payload.

~~~sh
rustc --edition=2021 -O -C overflow-checks=yes -D warnings check.rs -o /tmp/ratio-oracle
/tmp/ratio-oracle menus | diff - menus.tsv
/tmp/ratio-oracle | diff - results.tsv
/tmp/ratio-oracle prefix | diff - prefix.tsv
~~~
