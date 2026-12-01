# Matched greedy training control at 40 bits

Apply Neumann's empirical greedy multiplier-selection principle to the identical mod-256 candidates, table universe, greedy choices and tie order used for the surrogate menus. The implemented reference is a matched adaptation; the original Java service has its own multiplier and arithmetic conventions. Use 32,768 independently generated true balanced semiprimes for the reference, from seed 0x520bc9763d5ea134 xor width. Reuse the same-size odd-pair model from the strata protocol. Compare both pooled and four-bin policies for both training laws. Each pair of policies within one training law reuses the very same model rows.

For final evaluation, use two fresh balanced prime-product panels of 1,024 each, seeds 0x38ed2f6f1ac90273 and 0x76a4993abc01ef42 xor width. Skip a repeated evaluation product or one appearing in either training population before consulting the outcome. At 128 and 512 test positions report case-level paired outcomes, query counts with full cap on a miss, number of uniquely solved cases and panel totals. No test rows enter menu selection. Record all tables for independent timing.

## Matched comparison

| Policy | Hits out of 2,048 at 128 | Mean queries at 128 | Hits out of 2,048 at 512 | Mean queries at 512 |
|---|---:|---:|---:|---:|
| Odd-pair training, pooled | 1,303 | 80.04 | 1,994 | 122.73 |
| Prime-product training, pooled | 1,300 | 80.59 | 1,993 | 123.87 |
| Odd-pair training, four size bins | 1,392 | 73.98 | 1,989 | 110.11 |
| Prime-product training, four size bins | 1,404 | 74.59 | 1,995 | 109.10 |

Under the largest budget with the same four-bin design, genuine prime-product training solved six additional cases overall and required 1.01 fewer square queries per input than surrogate training. Six cases were successes with the surrogate alone and twelve were successes with the prime-trained reference alone. Each failed input is charged all allowed queries. The pooled policies differ by one hit. These data support using public product size as a conditioning variable with either law. They provide no performance superiority claim against the published greedy multiplier selection principle.

The test samples are independent of both synthetic training populations. The same 8,192 multiplier choices, admissibility test, budget, tables per policy and rules for ties apply. No comparison was made here to execution time of the Java implementation itself. [Neumann's multiplier chain generator](https://github.com/TilmanNeumann/java-math-library/blob/master/src/test/java/de/tilman_neumann/jml/factor/hart/HartMultiplierChainGenerator.java) · [Matched Rust implementation](prime_training.rs) · [Precomputed tables](prime-training-menus.tsv) · [All paired first hits](prime-training-rows.tsv.gz) · [Audited totals](comparisons.tsv)

~~~sh
rustc --edition=2021 -O -C overflow-checks=yes -D warnings prime_training.rs -o /tmp/ratio-prime-train
/tmp/ratio-prime-train menus | diff - prime-training-menus.tsv
/tmp/ratio-prime-train | gzip -c > /tmp/ratio-prime-training-rows.tsv.gz
python3 summarize.py | diff - comparisons.tsv
~~~
