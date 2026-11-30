# Stopping a few ECM curves before or after the general TIFA schedule

Across two fresh panels of 192 mixed-shape semiprimes, changing the final level's curve count gave the width-trained selector a speed ratio of **0.9964×** against the retained general solver (paired 95% interval **0.9556–1.0524**). The selector used the unchanged general policy at 96 bits and the longer partial level at 112 and 128 bits. It took 527.424 µs against 514.295 µs on the first panel, and 541.092 µs against 550.403 µs on the second. Its predeclared criterion required a gain on each panel and a pooled interval above one. [Complete estimates](curve_cut-summary.tsv) · [Frozen study](curve_cut-freeze.json) · [Fitted route](curve_cut-policy.cfg)

| Maximum ECM curves after the common p−1 attempt | 96 bits | 112 bits | 128 bits | Pooled mean, µs |
|---|---:|---:|---:|---:|
| Short cap | 3 | 5 | 9 | 584.566 |
| Retained general | 4 | 7 | 11 | **532.349** |
| Long cap | 5 | 9 | 14 | 533.964 |
| Width-trained selector | 4 | 9 | 14 | 534.258 |
| Stock TIFA 0.5.2, general | 4 | 7 | 11 | 563.714 |
| Retained TIFA, sieve-first | — | — | — | 1,333.556 |

The short policy removes approximately half the last accepted level. The long policy adds about half of the first skipped level. Each follows TIFA's unchanged curve sequence through the selected cap and returns immediately upon finding a factor. The scalar Rust policy supplies its cap by input width only. The native adapter applies it to the single-thread general prepass at the three tested widths. The released iterator already supports partial levels on another path. The general ECM prepass admits whole levels by default. The experiment changes where this existing sequence stops. [Rust caps](curve_cut.rs) · [Build and upstream changes](curve_cut_build.py) · [TIFA release](https://pypi.org/project/tifa-factor/0.5.2/) · [Lenstra on ECM and small factors](https://pages.cs.wisc.edu/~cs812-1/Lenstra1987.pdf)

The default route and the selected route call the same general library at 96 bits. The ratio for that control was 0.98555× (0.97516–0.99461). The measurement times each arm in its own process and permits small process-order and scheduling differences. The direct short cap in the 96-bit subgroup gave 1.04686× (1.03968–1.05422) on the two confirmation sets, although it was slower in training. On all 192 inputs it gave 0.91068× (0.83829–0.98197). At 128 bits the direct longer schedule gave 1.448× (0.992–2.350) on the 16 inputs with a 32-bit smaller factor, and 0.942× (0.934–0.950) on the 16 balanced products. [Width and factor-size results](curve_cut-summary.tsv) · [Training results](curve_cut-train.tsv)

## Method and reproduction

All solvers used one software thread on the same Apple M5 Max. The training set had 96 old products divided equally among three widths and four shapes. At each width the two factors either had similar bit length or the smaller prime had exactly 20, 26 or 32 bits. The test froze its four candidate policies before training. It selected the lowest mean of the per-input median complete times at each width, and wrote the Rust routing table before generating the two fresh 96-product panels. A fifth fixed arm used stock TIFA. The training and confirmation routines included one separate warm-up per arm and width and rotated process order across rounds. Native factorization, sorted output factors, exact FLINT primality checks and product reconstruction were inside the per-input timing scope. The parent checked each pair against independently PARI-certified labels. All **2,400 training and 6,912 confirmation calls** produced the correct pair with zero external fallbacks. Bootstraps resampled paired inputs within each panel, width and shape, with 2,000 draws. These memory-resident services use the same GMP and FLINT libraries and the same width-dependent sieve grid. [Training cases](curve_cut-train-cases.tsv.gz) · [First confirmation](curve_cut-test_a-cases.tsv.gz) · [Second confirmation](curve_cut-test_b-cases.tsv.gz) · [Inputs](curve_cut-inputs.tsv) · [Frozen training digest and holdout labels](curve_cut-seal.json)

Build the preceding shape and width-switch libraries first, using the same retained 0.5.2 archive. Supply separate new build and result directories. The two native caps share the original scalar build flags and the retained verification service. The local build manifest records executable, library and source digests. [Upstream dependency builds](hybrid_shape.md) · [Sieve-first library](sieve_switch.md) · [Study implementation](curve_cut_study.py)

~~~sh
python3 -B curve_cut_build.py "$wide_build" "$shape_build" "$release" "$archive" "$sieve_build" "$cut_build"
for stage in freeze train select inputs test_a test_b summary; do
  python3 -B curve_cut_study.py "$stage" "$cut_build" "$grid" "$libpari" "$out" || exit
done
~~~

An untimed replay ran the release's initial p−1 attempt and enumerated the subsequent native curve outcomes without supplying either factor. At widths 96, 112 and 128 the short, general and long caps found respectively 31/31/33, 36/42/44 and 44/47/48 factors among 64 cases per width. Every returned divisor equaled one of the certified labels. In the two small 96-bit panels, the fourth curve never supplied the first split. A larger, separately frozen test of the three-curve rule found 18 such splits. [First-hit ledger for the two initial panels](curve_cut-trace.tsv) · [Larger 96-bit confirmation](curve_cut_confirm.md) · [Diagnostic driver](curve_cut_trace.py) · [Native probe](curve_cut_trace.c)

~~~sh
python3 -B curve_cut_trace.py "$release" "$gmp" "$out/curve_cut-inputs.tsv" "$out/curve_cut-trace.tsv"
~~~
