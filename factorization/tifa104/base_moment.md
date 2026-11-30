# How much could a better SIQS multiplier save?

On 264 fresh balanced semiprimes of 72–104 bits, we factored every input with **every multiplier admitted by TIFA 0.5.2**. That gave 3,957 distinct input–multiplier pairs. On each input an ideal selector that knew the full trajectory in advance could minimize the number of sieve positions filled. Summed across both panels it would reduce 177,778,380 positions to 166,928,958, a ratio of **1.065×**. Stock's choice tied the minimum on 193 of 264 inputs. The largest individual ratio was 1.778×. These are exact counts for the original schedules, factor-base sizes and multiplier list. They also include retries through complete factor recovery. [Work for every allowed multiplier](base_moment-work.tsv) · [Per-input minima and both rules](base_moment-choice.tsv)

| Balanced-hint complete factoring time, µs | Panel A, 132 inputs | Panel B, 132 inputs |
|---|---:|---:|
| Ordinary Knuth–Schroeppel choice | 184.397 | 186.187 |
| Multiplier giving the fewest sieve positions | 181.984 | 184.208 |
| Lowest recorded per-input time across allowed choices | 179.540 | 180.928 |
| Speed ratio from the lowest recorded time | 1.027× | 1.029× |
| Ratio with selection and evaluation on separate repetitions | 1.024× | 1.027× |

A separate diagnostic measures the time to complete the ordinary scorer and run the specified multiplier. It executes all 3,957 pairs eight times, interleaving the inputs, with the same software thread and grid. All **31,656** outputs had the expected multiplier and both certified prime factors without an external fallback. The minimum of noisy estimates can overstate a speed advantage. We also chose a multiplier on four repetitions, tested it on the other four, then exchanged the roles. This tests the same inputs twice and would require prior knowledge of each input's timings. It does not describe a practical input-only selector. The work-minimizing choice and time-minimizing choice can also differ. [Observed and split-sample results](base_moment-time-summary.tsv) · [Individual costs](base_moment-time.tsv.gz) · [Freeze and verification](base_moment-time-freeze.json) · [Timing procedure](base_moment_time.py)

## A candidate that uses the actual size of the factor base

The native Knuth–Schroeppel rule estimates the log contribution of small primes to quadratic polynomial values. Its scoring horizon is a fixed prefix of the prime list for a given input size, while its actual factor base has a fixed *number* of eligible primes. Different multipliers can therefore end their bases at different primes. Here we rerank multipliers using a positive moment of the smooth part, truncating at the actual last prime for each candidate. The earlier positive-moment experiment on Kleinjung MPQS used a fixed cutoff common to all multipliers. [Pomerance on the quadratic sieve](https://math.dartmouth.edu/~carlp/PDF/paper52.pdf) · [TIFA 0.5.2](https://pypi.org/project/tifa-factor/0.5.2/) · [Earlier fixed-cutoff score](../lp104/README.md)

Let $K=kN$, with squarefree $k$ and no factor common to $k$ and $N$. For the reference polynomial $x^2-K$, let $x$ be uniformly distributed modulo successive powers of each odd prime $p$. If $K$ is a nonzero square modulo $p$, then there are exactly two roots at every power. Thus $P(v_p\ge e)=2/p^e$ for $e\ge1$. If $p$ divides $k$ then $v_p$ equals 1 with probability $1/p$ and equals zero otherwise. Inert primes have valuation zero. For $0<t<1$ the respective local moments are
$$
M_s(p)=1+\frac{2(p^t-1)}{p-p^t},\qquad M_r(p)=1+\frac{p^t-1}{p},\qquad M_i(p)=1.
$$
These identities follow by summing the valuation tails. By the Chinese remainder theorem the moments multiply on every finite set of primes, first for capped valuations and then by monotone convergence. For $t=1/4$ the fraction in the split increment equals $2/[u(u^2+u+1)]$ with $u=p^{1/4}$. The scorer sums the logarithms over the first $S-1$ eligible odd primes, where $S$ is the native base size including 2. It subtracts $(t/2)\log k$ to account for the usual $\sqrt{k}$ size scaling. This final adjustment and using the moment as a predictor of relation arrival are heuristics. The true SIQS reduced polynomial has a different local law at primes dividing its leading coefficient. Matrix rank, large-prime pairing and extraction also affect elapsed time. [Local law for the actual reduced polynomial](poly_bias.md) · [Finite prime-power checks](base_moment_checks.py)

The prospective native candidate changed only the restricted-residue case, where all eligible $kN$ equal 1 modulo 8 and the two-adic factor is common. In this release the restriction ends at 100 bits. Thus the measured candidate is active at 72–99 bits in this study and uses the ordinary scorer at 100–104. For the latter widths all 41 odd squarefree $k\le97$ are admitted. The observer also calculates a separate *offline* finite-base score on these 40 inputs with the two-adic factor included. At odd $K$ the factor $E[2^{t v_2}]$ equals $(1+2^{3t}/(2-2^t))/2$ if $K=1\bmod 8$, $(1+2^{2t})/2$ if $K=5\bmod 8$ and $(1+2^t)/2$ otherwise. This follows by splitting the parity of $x$ and counting odd square roots at each power. Across the 40 inputs this changed eight choices and reduced 63,768,750 filled positions to 60,083,700. The offline score omits its selection cost. [Independent Euler-criterion scorer and every native choice](base_moment_oracle.py)

## Measured cost of the prospective rule

| Policy and panel | Stock µs | Existing combined µs | Moment candidate µs | Combined / candidate, paired 95% interval |
|---|---:|---:|---:|---:|
| Default, A | 235.359 | 214.468 | 220.306 | 0.97350 (0.96884–0.97819) |
| Balanced, A | 198.857 | 179.234 | 181.832 | 0.98571 (0.98219–0.98933) |
| Default, B | 232.277 | 214.111 | 216.915 | 0.98707 (0.98330–0.99144) |
| Balanced, B | 198.153 | 180.300 | 182.659 | 0.98708 (0.98297–0.99192) |

The new rule changed 13 choices per panel, 26 in total. In this matched six-order experiment every one of the 9,504 calls returned the verified factor pair with zero fallback. The native candidate increased mean time on both independent panels under both input policies. Its Rust object has 41,464 bytes of read-only constants on the test host. Median peak process RSS across four launches for the combined and candidate general services was 5.797 and 5.680 MiB; the respective balanced-hint measurements were 4.609 and 4.734 MiB. The fixed table extends through the first 1,024 primes; the ordinary scorer handles unsupported inputs or a table exhausted before a base is complete. The regular CLI passed 151 checks and the archive passed all 20 upstream C tests. [Timing summary](base_moment-summary.tsv) · [Raw paired observations](base_moment-cases.tsv.gz) · [Peak RSS](base_moment-rss.tsv) · [Frozen settings](base_moment-freeze.json)

## Reproduction

Use the generic 0.5.2 build, combined root-only and weighted archive, expanded sieve source, and two one-thread drivers listed in the package instructions. The general and balanced comparisons include the same native libraries, setup, optional prefixes, verification and factorization interface. The forced-multiplier run uses the balanced hint throughout to expose the SIQS path. The scores, filled positions and independently timed runs carry separate counters. [Build the strong comparison package](root_product_study.md) · [Scalar Rust score](base_moment.rs)

~~~sh
python3 -B base_moment_build.py "$stock" "$combined" "$expanded" "$drivers" "$flint" "$gmp" "$mpfr" "$build"
for step in freeze measure summarize; do
  python3 -B base_moment_study.py "$step" "$build" "$grid/siqs.tuning" "$libpari" "$results" || exit
done
python3 -B base_moment_oracle.py "$build" "$grid/siqs.tuning" "$results"
python3 -B base_moment_time.py build "$stock" "$combined" "$drivers/driver-balanced.c" "$flint" "$gmp" "$mpfr" "$replay"
python3 -B base_moment_time.py measure "$replay" "$grid/siqs.tuning" "$results"
python3 -B base_moment_time.py summary "$results"
python3 -B base_moment_checks.py "$build" "$grid/siqs.tuning" "$results"
~~~
