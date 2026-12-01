# Product strata before evaluation

At 32, 40, 48, 56, and 60 bits generate one width-specific model population of 32,768 odd integer pairs, uniform under the same size and four-prime coprimality requirements as the previous model. Use seed 0xb39adc20541bd4f8 xor bit width. Compute three first-position menus from this same population. The pooled menu sees all rows. The shape menu divides [2^(w-1),2^w) into four intervals of equal length and sees only rows from that interval. The combined menu additionally conditions on the eight odd residues of N modulo 16, for 32 cells. Use the same greedy rule and 512-multiplier horizon. Report the older width-only table trained on 2,048 pairs as a further control, without using its model cases in the three new fits. Keep budgets 128 and 512. The comparison measures additional information from public N, with sampled row count, memory and materialization overhead visible.

Evaluate on independently generated prime panels using seeds 0x49bf74013c168a95 and 0x9a75612b80de3574 xor width. Both panels have 256 inputs per width. Confirm there are no collisions between these two panels. Earlier panels or performance observations do not enter the sampled rows, greedy scores or tie order. Report early-exit counts, full coverage and raw per-input paired results on both seeds. No tuning on these seeds. Arithmetic comparisons only; any performance claim needs a separate native timing run.

## Results

| Width | Baseline 2,048 model rows | Pooled 32,768 | Four size intervals | Size and low residue |
|---:|---:|---:|---:|---:|
| 32 | 511 / 23.8 | 512 / 18.1 | 512 / 15.6 | 511 / 18.1 |
| 40 | 457 / 142.9 | 491 / 126.7 | 488 / 112.4 | 456 / 134.2 |
| 48 | 198 / 389.1 | 224 / 374.8 | 239 / 368.2 | 176 / 400.4 |
| 56 | 39 / 484.9 | 55 / 480.0 | 63 / 476.4 | 30 / 490.8 |
| 60 | 13 / 503.6 | 31 / 496.0 | 27 / 496.0 | 9 / 505.4 |

Each entry reports hits out of 512 and mean square queries with a maximum of 512, including the whole limit on a miss. Knowing the public product size helped at 32 and 40 bits compared with the same training population, while further splitting by the low residue left some cells with few representative training pairs. The four-bin schedule costs 4,096 bytes per width using 16-bit entries. The pooled table costs 1,024 bytes and the combined policy costs 32,768 bytes per width. The source can construct any of them. [Construction and checked raw positions](strata.rs) · [Exported four-bin lists](shape-menus.tsv) · [Paired records](strata-rows.tsv.gz) · [Per-panel totals](comparisons.tsv) · [Matched comparison against training on genuine semiprimes](prime-training.md)

~~~sh
rustc --edition=2021 -O -C overflow-checks=yes -D warnings strata.rs -o /tmp/ratio-strata
/tmp/ratio-strata | gzip -c > /tmp/ratio-strata-rows.tsv.gz
/tmp/ratio-strata menus | awk -F '\t' 'NR==1 || $2=="shape"' | diff - shape-menus.tsv
~~~
