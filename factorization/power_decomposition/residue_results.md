# Recovering a small factor that breaks an exact power

For $n=s b^k$, the extra factor $s$ can leave the observable prime multiplicities with gcd one, even when $k$ is large. Modulo a small integer $m$, the possible invertible $k$-th powers sometimes occupy only a small subgroup. Then $s$ belongs to one of a short list of residue classes computed from $n$. Our scalar Rust implementation combines these conditions across coprime moduli, tries members of the classes up to 1,048,575, and requires exact divisibility. It can also return a proper factor when the input is unrelated to the construction. The full solver sees the integer alone. For a miss, PARI completes its factorization. For a hit, the solver removes every copy of the divisor, factors the pieces, merges multiplicities and checks every distinct output prime with A4 v2. [Finite-group identities and prior work](residue_theory.md) · [Scalar implementation](residue_image.rs) · [Native and fault-path checks](residue_driver.md)

## Two independent resident comparisons

Each cell below shows mean whole-input microseconds with one computing worker. The paired entries report two disjoint sets of 16 measured numbers per family. Inputs included 13-, 15-, 17- and 19-bit extra primes with exponents sampled uniformly from 5 through 96. The competition included a GMP tree of prime products, FLINT trial division against all primes below the same bound, the simpler residue projections, a full power-aware solver without a search and direct PARI. Setup is shared by requests in the same process. [Frozen design and input generator](residue_protocol.md) · [First complete results](witness1_summary.tsv) · [Second complete results](witness2_summary.tsv)

| Input | Rust residue-class search | GMP prime-product tree | Direct PARI | Small factor recovered by Rust |
|---|---:|---:|---:|---:|
| Independent small prime multiplying a power | 169.88 / 204.55 | 264.22 / 279.15 | 578.2 / 598.6 | 15/16 and 14/16 |
| Small prime also present in the base | 90.70 / 78.85 | 178.65 / 237.78 | 347.2 / 398.0 | 15/16 and 16/16 |
| Exponents selected for many divisors | 112.24 / 112.91 | 343.07 / 313.95 | 666.8 / 669.7 | 16/16 and 16/16 |

In the repeated-factor family, the time ratio relative to the GMP product tree was **1.97×** (paired 95% interval 1.23–2.99) and **3.02×** (2.37–3.56). The tree found the small factor on all 32 inputs. Its average search times alone were 126.39 and 175.43 µs, against 12.73 and 16.03 µs for Rust. All four averages in this comparison return the complete factorization. With two workers available, Rust took 92.22 and 79.08 µs, and the GMP tree took 178.66 and 238.54 µs. The Rust probe itself is sequential. The Rust process peaked at 17.75 and 16.92 MiB with one worker; the tree used 22.67 and 21.66 MiB. [First paired intervals](witness1_ratios.tsv) · [Second paired intervals](witness2_ratios.tsv)

With a multiplier above the search bound, all three Rust probes and both bounded small-prime searches missed on all 32 inputs. For 32 uniformly sampled 192–204-bit integers, broader residue-class search averaged **172.51 and 190.02 ms**, compared with direct PARI's **173.14 and 189.51 ms**. Finding a small divisor often left the expensive part of the factorization to the general solver. In both exact-power families the maximal-exponent stage bypassed these searches entirely. The two main comparison panels produced 15,680 complete formal factorizations, with 51,030 A4 calls, all matching the independently proved factor labels. [Independent output, call and label audits](witness_analysis.py) · [First audit](witness1_check.json) · [Second audit](witness2_check.json)

## Stock Pollard–Brent and elliptic-curve probes

We reran the four multiplier families in the same driver and reused their input panels for two additional native FLINT competitors. Their per-request limits were two Brent attempts with iteration parameter 1,024 or four ECM curves with bounds 50 and 500. A miss receives the same full PARI fallback. The normalized times include the correct output even when a probe returns a larger or different useful divisor. Parameter tuning of other Brent or ECM schedules remains an open comparison. [Controls, budgets and references](classical.md) · [First run](witness1_classical_summary.tsv) · [Second run](witness2_classical_summary.tsv)

| Family, one worker | Rust residue classes, µs | GMP tree, µs | Pollard–Brent, µs | ECM, µs |
|---|---:|---:|---:|---:|
| Independent small prime | 167.72 / 199.04 | 256.44 / 277.01 | 1,187.51 / 1,371.43 | 4,418.34 / 2,667.18 |
| Small prime also in the base | 89.04 / 74.95 | 175.07 / 233.95 | 619.45 / 1,229.13 | 1,438.74 / 2,719.38 |
| Above the Rust bound | 31,723.13 / 26,784.48 | 32,291.30 / 27,330.11 | **15,495.13 / 17,018.66** | 20,118.89 / 19,459.30 |

The bounded Rust search wins on the small-multiplier populations in these measurements. Pollard–Brent wins the above-bound comparison on both panels. Repeated measurements of the same numbers test implementation costs; the two independently drawn groups are the replication units for population claims. [Ratios on the first panel](witness1_classical_ratios.tsv) · [Ratios on the second panel](witness2_classical_ratios.tsv)

## One request per fresh process

Cold process startup changes the ranking. On four repeated-factor inputs tested in three rotations with fresh processes, complete external latency averaged **9.46 ms for direct PARI, 10.56 ms for Rust and 17.64 ms for the product tree**. The operating system's file cache was warm. In resident processes, Rust's one-worker setup averaged about 6.2 ms across panel medians and the tree's about 12.9 ms. [Cold protocol](residue_cold.md) · [Cold results](cold_summary.tsv) · [Raw single-request calls](cold_calls.tsv.gz)

## Reproduction

Build the original power recognizer and hybrid driver first using the instructions in the [power study](README.md). Then run the following in this directory with the libraries identified in the build manifests.

~~~sh
python3 -B residue_build.py
python3 -B residue_driver_build.py
python3 -B residue_check.py
python3 -B residue_driver_check.py
python3 -B residue_oracle.py --check
python3 -B residue_panel.py
python3 -B residue_bench.py freeze
python3 -B residue_bench.py witness1
python3 -B residue_bench.py witness2
python3 -B witness_analysis.py witness1 witness2
python3 -B residue_cold.py
python3 -B classical_build.py
python3 -B classical_bench.py
~~~
