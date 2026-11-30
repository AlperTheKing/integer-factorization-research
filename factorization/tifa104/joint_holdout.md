# Joint scalar factoring package on fresh balanced semiprimes

The package combines reflected root reads for the negative sieve half with a factor-base limit of 1,024 for the one-chunk scalar fill. On 80 fresh balanced semiprimes it improved on the previous three-kernel package in both prespecified width groups. Against stock TIFA the ratio was **1.087×** in each group. The measurements cover 10 specific widths from 72 to 128 bits on one Apple M5 Max thread. [Frozen protocol and binary hashes](joint_holdout-freeze.json) · [Paired summaries](joint_holdout-summary.tsv)

| Sample and SIQS settings | Stock µs | Previous package µs | Joint package µs | Previous / joint (95% interval) | Stock / joint (95% interval) |
|---|---:|---:|---:|---:|---:|
| 72, 80, 88, 96, 104 bits, shared official grid | 231.594 | 215.875 | 213.100 | 1.01303 (1.00811–1.01779) | 1.08679 (1.07070–1.10549) |
| 112, 116, 120, 124, 128 bits, built-in settings | 1,738.581 | 1,716.434 | 1,599.754 | 1.07294 (1.07034–1.07559) | 1.08678 (1.08021–1.09378) |

A separate repeat used the default interface on 132 previously measured balanced inputs, covering all widths 72–104, with the same official table for all three arms. Both factors and their product were verified on 2,376 calls, with zero fallbacks. Stock averaged 251.700 µs, the previous package 235.717 µs and the expanded package 231.328 µs. The stock/expanded ratio was 1.08806 (paired 95% interval 1.08067–1.09532). Input selection and table tuning predated this repeat. [Default-mode summary](joint-default-summary.tsv) · [Observations](joint-default-cases.tsv.gz) · [Reproduction](joint_default.py)

The joint package won on 29 of the 40 narrower inputs and all 40 wider inputs against the previous package. It won on all 80 against stock. The primary ratios compare the joint package with the previous one. The stock comparisons describe the cumulative gain. The previous package had already changed the scanner, one-chunk fill and final candidate-batch policy. This experiment measures the two new changes together. [Earlier package](tail_holdout.md) · [Isolated wider fill](wide_holdout.md) · [Isolated reflected reads](reflect-holdout-summary.tsv)

## Inputs and measurement

The three programs used the same single-input driver and TIFA's balanced-input setting. Only the product reached the factoring API. The joint service linked the public static archive. Each native call returned both prime factors for verification. The study froze the three executable hashes, the tuning file, two sampler seeds and six arm permutations before drawing the inputs. PARI certified both primes in each pair. Each width contributed eight distinct products, disjoint from the project's other input manifests. [Certified inputs](joint_holdout-inputs.tsv) · [Official tuning file and training](tune.md)

Each program occupied each measurement position twice within each group. The order of inputs varied across passes, with the same order for each arm within a pass. The narrower group used the same native grid file for all three arms. The wider group used an empty tuning directory for each process so that all three picked TIFA's built-in settings. All 1,440 results matched their certified labels, with zero fallback calls. [Raw observations](joint_holdout-cases.tsv.gz) · [Batch counts and fallbacks](joint_holdout-runs.tsv)

The times are arithmetic means of the six-pass median wall time for each input. The displayed intervals resample input pairs 4,000 times within each exact bit width. They describe variation over these sampled inputs. The study measured one host with one software thread per process and disabled compiler loop and SLP vectorization in the factoring kernels.

## Reproduction

From this directory, use the stock and previous-package builds of the 72–128-bit service and the service linked to the joint static archive. Supply the frozen grid under its native filename. The following commands use this experiment's build paths and a fresh output prefix.

```sh
stock=/private/tmp/tifa104-extend-v1/stock
previous=/private/tmp/tifa104-extend-v1/merged
joint=/private/tmp/tifa104-expanded-lib/service
grid=/private/tmp/tifa104-tune-study/trained/grid/siqs.tuning
pari=/private/tmp/asal-cm-build/pari/lib/libpari.dylib
out=/private/tmp/joint-replay
for step in freeze generate check time; do
  python3 -B joint_holdout.py "$step" "$stock" "$previous" "$joint" "$grid" "$pari" "$out" || exit
done
```

The replay regenerates the archived inputs and prime labels from the seeds and checks overlap with every other input manifest. Each timing pass verifies all factorizations. The final tables include the secondary stock / previous-package comparisons. [Study driver](joint_holdout.py)
