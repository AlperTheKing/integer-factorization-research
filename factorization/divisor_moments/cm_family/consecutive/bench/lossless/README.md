# A smaller schedule that preserves composite splits

The input-independent ideal calculation retains 145 of the 276 triangular comparisons at $K=24$, and 577 of 1,128 at $K=48$. It aims to distinguish the same pairs of local equality patterns at the hidden primes. A per-curve comparison succeeds when at least one index pair matches at exactly one prime. [Derivation and mask generator](../../README.md) · [Compiled masks](../../lossless_masks.rs)

On 288 balanced semiprimes of 48–60 bits, the full and reduced schedules always reached their first proper divisor on the same curve and at the same stage. At $K=48$ the time to extract the complete factor pair fell by factors of **1.232×** on the primary panel and **1.234×** on the confirmation panel, including curve preparation and any fallback. Edwards micro-ECM was the fastest standalone service in all three widths on both panels. [Protocol](protocol.md) · [Full results by width and pass](summary.txt)

| Panel | Method | Direct family hits / 144 | Extraction µs | With A4 µs |
|---|---|---:|---:|---:|
| Primary | Full 24 | 3 | 26.45 | 81.88 |
| Primary | Reduced 24 | 3 | 24.75 | 80.34 |
| Primary | Full 48 | 8 | 39.43 | 94.92 |
| Primary | Reduced 48 | 8 | 32.01 | 87.35 |
| Primary | Original wheel | 8 | 26.26 | 81.00 |
| Primary | Edwards | — | 12.03 | 66.81 |
| Confirmation | Full 24 | 5 | 25.02 | 78.94 |
| Confirmation | Reduced 24 | 5 | 23.19 | 77.12 |
| Confirmation | Full 48 | 14 | 36.84 | 90.42 |
| Confirmation | Reduced 48 | 14 | 29.84 | 83.61 |
| Confirmation | Original wheel | 8 | 24.81 | 78.50 |
| Confirmation | Edwards | — | 10.90 | 65.06 |

The primary and confirmation inputs are disjoint. Both were previously used for the prime-norm comparison. The reduction algorithm used the ideal signatures for the specified cutoff and received no corpus labels. At each width and in both panels the 48-index reduction improved mean extraction over the corresponding full arm. Each time above is the mean of per-input medians across four interleaved single-caller passes. All 6,912 timed outputs passed A4 on both factors and matched the independent labels. Exclusive host use, frequency and core affinity were uncontrolled. [Primary timings](primary.tsv.gz) · [Confirmation timings](confirmation.tsv.gz)

## Exact local post-run check

All four curve positions were replayed on each input, including positions skipped after an early hit. There were 1,152 positions in total at each cutoff. We then recomputed those points from the marked seed independently in both prime fields using affine addition and binary scalar multiplication. For each index pair the check records which of the two local abscissa equalities hold. On both panels the full and reduced schedules agreed on whether a factor was observable in every position, even in cases where some comparisons matched in both fields. For these finite cases they also agreed on which individual prime divisors could be exposed. The general construction guarantees the existence of a proper divisor. All four composite-order curve hits lost by the prime-norm schedule were retained. [Local finite-field check](local.rs) · [Primary local counts](primary_local.tsv) · [Confirmation local counts](confirmation_local.tsv) · [Primary composite replay](primary_audit.tsv.gz) · [Confirmation composite replay](confirmation_audit.tsv.gz)

## Precomputation and reproducibility

The full and reduced schedules have identical compiled mask sizes at each cutoff, 192 bytes and 384 bytes respectively. The per-curve coordinate tables have 384 and 768 bytes. These masks are universal at the given cutoff. In nine fresh process calls after warm-up, the offline Rust generator took median 3.284 ms for $K=24$, 10.394 ms for $K=48$, and 10.756 ms for both together on the benchmark host. Each complete pair of generated tables matched the published constants byte-for-byte. The single-input clocks reuse these tables; a caller generating the tables for a single query would need to add this offline cost. [Offline timings](offline.tsv) · [Generator](../../masks.rs)

The small driver generator starts with the pinned previous source and replaces its sparse constants, arm labels and untimed audit commands. The arithmetic, success rules and timed order are shared with the earlier study. The independent audit uses public prime labels only after the timed runs. [Driver generation](build.py) · [Output auditor](summarize.py)

~~~sh
python3 build.py /tmp/safe-driver.rs
~~~

Compile that Rust source using the flags and native library paths in the [wide build](../../../../octahedral/wide/README.md), then run from this directory.

~~~sh
/tmp/asal-cm-safe-bench bench ../inputs.tsv
/tmp/asal-cm-safe-bench audit ../inputs.tsv
/tmp/asal-cm-safe-bench local ../labels.tsv
python3 summarize.py
~~~
