# Uniform integers at 192–204 bits

The residual dispatcher took **95.024 and 69.836 ms** on two fresh panels of uniformly sampled, fixed-width integers. Stock wide Brent using the same completion path took **94.606 and 69.817 ms**. The paired reference/residual ratios were **0.996** (95% interval 0.992–0.999) and **1.000** (0.997–1.001). The dispatcher had the lower per-input median on 12 of 32 and 13 of 32 inputs. On this population the extra structure-aware search delivered no reproducible speed gain. [Population and comparison protocol](ordinary_protocol.md) · [K paired results](ordinary_k_ratios.tsv) · [L paired results](ordinary_l_ratios.tsv)

| Complete single-worker factoring, ms | K mean | L mean | K median | L median |
|---|---:|---:|---:|---:|
| Residual dispatch | 95.024 | 69.836 | 44.491 | 46.172 |
| Wide Brent | 94.606 | 69.817 | 43.667 | 45.438 |
| Raw small gcd then wide Brent | 94.798 | 69.744 | 43.713 | 45.380 |
| Stock residual strategy | 94.901 | 69.723 | 44.405 | 45.618 |
| Direct PARI | 94.758 | 69.697 | 44.040 | 45.288 |

The complete-time mean exceeds the median appreciably. The slowest residual input accounted for 27.6% and 23.0% of its panel's total. Removing each paired case in turn gave wide/residual mean ratios of 0.99496–0.99651 and 0.99925–1.00033. Finishing the factorization after the initial searches took **94.749 and 69.687 ms**, or 99.71% and 99.79% of residual latency. The bounded search itself took 0.172 and 0.055 ms, and A4 took 0.099 and 0.090 ms. A large gain on this population would require reducing work in the remaining factorization. [K complete phase and width breakdowns](ordinary_k_summary.tsv) · [L complete phase and width breakdowns](ordinary_l_summary.tsv)

The generator excluded all 1,860 earlier numbers and froze a digest for each fresh raw-integer sequence before labeling it. Each panel contributed eight formal integers and one warm-up at each of 192, 196, 200 and 204 bits. Among the 64 formal draws there were 31 even integers and zero primes. All 960 formal factorizations agreed with the independently proved prime vectors, and all 5,280 required A4 calls were recorded. [Pre-label sequence digests](ordinary_design.json) · [PARI factor and primality audit](ordinary_input_audit.json) · [K raw calls](k_calls.tsv.gz) · [L raw calls](l_calls.tsv.gz)

The original single-worker benchmark driver, solver binaries and numeric-library digests are recorded with the measured data. From this directory, regenerate the fixed population and rerun its measurements in the following order.

~~~sh
python3 -B ordinary.py design
python3 -B ordinary.py label
python3 -B ordinary.py freeze
python3 -B ordinary.py k
python3 -B ordinary.py l
python3 -B ordinary_results.py
~~~
