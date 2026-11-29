# Multiplier selection and large-prime relations in small MPQS

We compared ways of choosing the multiplier k in Kleinjung’s multiple-polynomial quadratic sieve on synthetic integers of 72–104 bits. The timed methods fully factor each integer. A separate untimed experiment follows individual sieve relations to determine when a proper factor becomes available. The mathematical comparisons below apply to the pinned kernels, input sizes and allowed multipliers. [Pinned implementation](https://github.com/bbuhrow/yafu/tree/aa04cda61605377f0bc1ea12c167d45aa9ebe0d0/factor/kmpqs) · [Experiment protocol](../PROTOCOL.md)

## Complete factorization on two fresh mixed cohorts

Each cohort contains 288 previously unused integers, equally divided among uniform integers, balanced three-prime products and balanced two-prime products. Twelve complete methods received only N. All 41,472 timed calls and 6,912 warmups matched the certified factors with multiplicity. The score changes apply only when the recursive service reaches MPQS. The controls include the original binary, its original choice in the modified binary, FLINT, PARI and the existing ECM schedules. Reported means are in µs per original input. [Full service](service.c) · [Frozen comparison](service-protocol.md) · [Primary table](../results/lp104-service-summary.txt) · [Independent replication](../results/lp104-service-repeat-summary.txt)

| Inputs and policy | First cohort | Replication |
|---|---:|---:|
| Balanced two-prime, direct original MPQS | 252.247 | 324.599 |
| Balanced two-prime, direct classical score | 225.630 | 289.789 |
| Balanced two-prime, direct positive moment, t = ¼ | **221.032** | **288.891** |
| Equal three-way mix, width-based ECM/MPQS with original score | 183.568 | 204.705 |
| Equal three-way mix, width-based ECM/MPQS with classical score | **170.082** | **188.688** |
| Equal three-way mix, width-based ECM/MPQS with positive moment, t = ¼ | 172.712 | 191.363 |

Relative to original MPQS on the balanced two-prime class, the t = ¼ rule gave 1.141× and 1.124×. Its incremental speed ratios over the classical rule were 1.021× and 1.003×. Paired 95% bootstrap intervals were 1.007–1.035 and 0.982–1.024 respectively. The replication leaves the incremental advantage of the positive moment over the classical rule unresolved. Across the equal mixture, the fastest fixed service on both cohorts used the classical score. On three-prime inputs the Edwards default and the YAFU size rule respectively won the two cohorts. Runtime conclusions depend on this mixture, input sizes and scalar implementation. [All paired ratios and intervals](../results/lp104-service-pairs.tsv)

## Which multiplier to choose

Fix an odd prime p ≤ 97 and put V = vₚ(x²−kN) for uniform x in the p-adic integers. For a nonzero quadratic residue kN mod p, Hensel lifting gives two roots modulo each pᵉ. Consequently Pr[V ≥ e] = 2/pᵉ. If p divides squarefree k once and is coprime to N, only V = 0 or 1 is possible and Pr[V = 1] = 1/p. A nonresidue gives V = 0. All our candidate k satisfy kN ≡ 1 mod 8, so the contribution at 2 cancels when comparing them.

Set z = pᵗ. For 0 < t < 1, summing the tail probabilities gives E[zⱽ] = 1+2(z−1)/(p−z) in the split case, 1+(z−1)/p in the ramified case, and 1 otherwise. We rank k by the sum of log(E[zⱽ])/t across these primes, minus ½ log k. Independence of the local quantities for a uniform residue follows from the Chinese remainder theorem at finite prime powers. The score estimates the tendency to accumulate small factors. The actual MPQS polynomials have prescribed coefficients, a finite interval and a stopping rule, so the score's effect on complete factoring requires measurement.

At t = 0 the limiting split and ramified contributions are 2 log(p)/(p−1) and log(p)/p. This is the classical multiplier rule described by Pomerance, restricted to our finite primes and candidate list. The pinned stock implementation has its own score, including a different penalty on k. Our positive-t rule gives extra weight to the upper tail of small-prime valuations. All rules use the same upstream candidate list and fixed size restrictions. Once k has been selected, its original upstream score determines the native parameter row. [Pomerance, “Use of a multiplier”](https://math.dartmouth.edu/~carlp/PDF/paper52.pdf) · [Murphy and Brent on smoothness and quadratic polynomials](https://maths-people.anu.edu.au/brent/pub/pub178.html) · [Score implementation](multiplier_build.py) · [Independent rank and local moment checks](multiplier_analyze.py)

These positive moments are standard local integrals of |x²−kN|ₚ raised to −t. For an unramified odd p, dividing by the moment of a uniform p-adic integer gives the particularly simple factor 1+χₚ(kN)(pᵗ−1)/(p−1), where χₚ is the Legendre symbol. Our experiment uses a fixed positive t to rank MPQS multipliers. The smooth-number saddle-point method of Hildebrand and Tenenbaum optimizes a different expression for the count of ordinary smooth integers. We have not established priority for the use of positive moments in multiplier selection. [Local zeta integrals](https://msp.org/obs/2020/4-1/obs-v4-n1-p13-s.pdf) · [Hildebrand and Tenenbaum](https://tenenb.perso.math.cnrs.fr/PPP/Psi%2B.pdf)

## Controlled multiplier experiment

For three independent seeds, the corpus has two balanced distinct-prime products of each width from 72 to 104 bits, 198 products in all. Both prime labels were certified with PARI before timing. The driver checks the product, certifies the two returned factors, and writes them in order. It falls back to FLINT on a native failure. All 14,256 timed calls and 2,376 warmups matched the labels without fallback. The table gives means of per-input six-sample wall medians on one arm64 thread. The work columns come from a separate deterministic replay. [Manifest](../results/lp104-inputs.tsv) · [Raw timings](../results/lp104-multiplier.tsv) · [Timing summaries](../results/lp104-multiplier-summary.txt) · [Work by seed](../results/lp104-work-summary.tsv)

| Selection rule | µs per input | Polynomials | Sieve positions | Candidates after scanning |
|---|---:|---:|---:|---:|
| Original compiled kernel | 297.030 | 15,853 | 60,910,080 | 109,643 |
| Original choice in the modified kernel | 280.408 | 15,853 | 60,910,080 | 109,643 |
| Classical score, t = 0 | 249.060 | 13,335 | 50,717,952 | 104,988 |
| Positive moment, t = ¼ | 244.903 | 13,104 | 50,208,512 | 105,683 |
| Positive moment, t = ½ | 252.438 | — | — | — |

The t = ¼ rule changed k on 87 inputs relative to stock and on 25 relative to the classical score. Relative to the original choice in the modified kernel its time ratio was 1.145×. Relative to the classical score the three seed-specific ratios were 1.028×, 0.993× and 1.030×. The pooled ratio was 1.017×, with a paired width-stratified bootstrap interval of 1.000–1.033. The different timings of the two original-choice builds show why attributing the full 1.213× over the untouched binary to the scoring formula would overstate its contribution. External host activity and compiler layout can affect these small time differences.

The native replay completed 2,178 checked factorizations across 11 policies. Whenever two policies chose the same k on an input, every work counter agreed. Giving each input the best eligible k among all eight ranks in hindsight, with a separate choice for each metric, reduced the totals to 11,974 polynomials, 47,055,104 positions, or 101,652 survivors. The largest reductions against the original in these three units are 1.324×, 1.294× and 1.079×. They constrain what multiplier selection alone can do to these counts on these schedules. [Per-input native counts and chosen multipliers](../results/lp104-work.tsv) · [Replay](work.py)

Each kernel uses the stock context sizes. The additional weights occupy at most 1,200 constant bytes per compiled variant of the kernel (two variants). The standalone timing harness keeps separate stock and modified contexts to make interleaving possible. Constructing both native contexts for one copy took 443 µs for stock and 422 µs for the modified copy on this run. The two copies and the raw timing array serve the experiment. A deployed fixed rule can use one copy. Earlier allocator measurements of the two warmed native sieve contexts gave about 2.43 MB. In the full-service runs the common tree owned 48,793 bytes. [Full-service initialization and memory](service.md) · [Native timing driver](multiplier.c) · [Build](multiplier_build.py)

## Can more relations or smaller tables close the gap?

Factoring the complete signed polynomial values of every survivor in the stock scan left at most one prime outside the input-specific factor base on **all 106,239 distinct sources**. Thus a two-large-prime graph had no two-prime edges to exploit. On a separate replay of 33 inputs, widening the score threshold by three bits increased total scanned candidates from 18,014 to 39,586. On those same inputs the first factor-producing polynomial arrived after 2,189 batches instead of 2,657 in aggregate. The number of candidates processed through those batches grew from 16,686 to 30,036. All the new useful relations had at most one large prime. These are exact counts at polynomial boundaries. [Lenstra and Manasse on two large primes](https://doi.org/10.1090/S0025-5718-1994-1250773-9) · [Verification and reproduction](graph.md) · [Complete graph comparison](../results/lp104-graph-summary.txt)

An independent paired full-factorization experiment on 264 balanced products varied factor-base size, interval length and the acceptance threshold. The best fixed change failed to beat stock consistently over the whole range. The combination of a one-eighth reduction in base size and a one-quarter reduction in interval length improved the 97–104-bit subgroup on both seeds. Applying that rule only above 96 bits on a fresh 132-product holdout took 251.977 versus 254.943 µs over all widths, and 535.109 versus 546.547 µs over the 32 larger products. The latter ratio was 1.021×, with a width-stratified paired bootstrap interval of 1.002–1.039. These times were measured independently of the multiplier experiment. [Fixed schedule and replication protocol](tune-protocol.md) · [Development measurements](../results/lp104-tune-summary.txt) · [Untouched holdout](../results/lp104-tune-confirm-summary.txt)

## Reproduction

Run in this directory with Python 3.10+, 64-bit FLINT, GMP, MPFR, PARI/GP and an unmodified YAFU checkout at the revision above. Export YAFU_SRC, GMP_PREFIX, FLINT_PREFIX, MPFR_PREFIX and PARI_PREFIX. The stock and modified kernels use the same C compiler, optimization level and scalar arithmetic. Commands for the relation traces are in the graph report.

```sh
out=/tmp/asal-mult-repro
mkdir -p "$out"
python3 -B inputs.py --gp "$PARI_PREFIX/bin/gp" > "$out/inputs.tsv"
python3 -B multiplier_build.py "$YAFU_SRC" "$out/kernel" "$GMP_PREFIX" "$FLINT_PREFIX" "$MPFR_PREFIX"
"$out/kernel/multiplier" < "$out/inputs.tsv" > "$out/multiplier.tsv"
python3 -B multiplier_analyze.py "$out/inputs.tsv" "$out/multiplier.tsv"
python3 -B work.py build "$YAFU_SRC" "$out/work" "$GMP_PREFIX"
python3 -B work.py run "$out/work" "$out/inputs.tsv" ../results/lp104-trace.tsv "$out/multiplier.tsv" "$out/work.tsv"
sh tune_build.sh "$out/tune"
python3 -B tune_inputs.py > "$out/tune-inputs.tsv"
"$out/tune/tune" < "$out/tune-inputs.tsv" > "$out/tune.tsv"
python3 -B tune_analyze.py "$out/tune.tsv" "$out/tune-inputs.tsv"
python3 -B tune_inputs.py 104543 > "$out/confirm-inputs.tsv"
"$out/tune/tune-confirm" < "$out/confirm-inputs.tsv" > "$out/confirm.tsv"
python3 -B tune_analyze.py --confirm "$out/confirm.tsv" "$out/confirm-inputs.tsv"
sh service_build.sh "$out/full"
"$out/full/service-check"
"$out/full/service" --seed 104561 --seed 104579 --seed 104597 > "$out/service.tsv"
"$out/full/service" --seed 104623 --seed 104639 --seed 104651 > "$out/service-repeat.tsv"
python3 -B ../portfolio104/analyze.py "$out/service.tsv"
python3 -B ../portfolio104/analyze.py "$out/service-repeat.tsv"
python3 -B service_pairs.py "$out/service.tsv" "$out/service-repeat.tsv"
```
