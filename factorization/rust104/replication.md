# Frozen scalar and parallel Rust replication

On 132 fresh balanced semiprimes from 72 through 104 bits, the frozen Rust direct MPQS averaged **1,695.645 µs per input** on one thread. Adding the fixed residue-selected ECM prefix gave **1,721.681 µs** and split zero inputs before MPQS. Established C MPQS averaged **289.499 µs** and was faster on every input. The Rust-to-C time ratio was 5.86. For the prespecified twenty 100–104-bit inputs, the corresponding direct times were 4,201.333 and 635.146 µs. [Paired scalar comparisons and uncertainty](replication_paired.tsv) · [Unaggregated Rust case observations](replication_cases.tsv) · [Nine C times per input](replication_external.tsv)

With 18 workers factoring different numbers, direct Rust processed the 132 inputs in **21.817 ms**, against **221.180 ms** in a one-worker pool. That is 10.14× throughput with 56.3% parallel efficiency. The three paired repeat ratios were 9.13×, 10.14× and 10.60×. The residue policy took 22.396 versus 226.066 ms (10.09×). For workers cooperating on a single number, the fastest direct setting averaged **896.960 µs at six workers**, or **1.87×** its one-worker latency in the same phase. Even this six-worker mean was 3.10 times the established single-thread C latency. [All run-level wall, CPU and RSS observations](replication_runs.tsv) · [Summary and repetition ranges](replication_summary.tsv)

| Workers | Direct batch ms | Residue batch ms | Direct one-number µs | Residue one-number µs |
|---:|---:|---:|---:|---:|
| 1 | 221.180 | 226.066 | 1,677.628 | 1,705.243 |
| 2 | 135.398 | 139.014 | 1,719.880 | 1,750.350 |
| 4 | 69.030 | 68.705 | 1,094.046 | 1,109.365 |
| 6 | 43.981 | 44.238 | 896.960 | 932.785 |
| 8 | 36.914 | 37.833 | 1,024.089 | 1,054.292 |
| 18 | 21.817 | 22.396 | 918.052 | 968.398 |

At 100–104 bits the direct one-number means for one, six and eighteen workers were 4,144.638, 2,144.954 and 1,936.898 µs. Eighteen workers therefore helped on this higher-width subgroup. For direct batch work the median whole-process CPU time increased from 222.823 ms at one worker to 338.224 ms at eighteen. Maximum peak process RSS over the three repeats rose from 3.688 to 10.875 MiB. In the one-number comparison direct MPQS peaked at 3.656 MiB with one worker, 4.438 MiB with six and 5.391 MiB with eighteen. These RSS values include the process and its workers. [Per-input records](replication_cases.tsv) · [All resource measurements](replication_summary.tsv)

## Inputs and timing

The earlier tuning used a different public panel. For this replication the Rust executable was already compiled before generating either seed. The public generator produced two inputs of each width per seed, 106003 and 106019. It checked disjointness against previous published input panels and used PARI to prove the prime labels. Only the modulus enters the factorization algorithms. The panel SHA-256 is `935eb2db111783c6f9e845e17fb7cf39b05f6df3009991a278c70a5f3d1a7cda`. The frozen Rust executable SHA-256 was `baeb9ce207817424338ab9b55331e85a8f7a8840a1ebb56783851ded24b52e7d`; the established C control was `d97457aac6c6e002e638856590f5bc90598367bdbd0fcdf4238d8cfa6bbcf8bb`. Both digests were rechecked after measurement. [Certified inputs](replication_inputs.tsv) · [Generator](inputs.py) · [Original configuration](PROTOCOL.md)

The ordered phases were scalar, independent-input batch, then cooperating workers on one input. Within each phase, every configuration ran in three new processes with input rotations 0, 47 and 89. The configurations under comparison retain their relative order from the primary shuffled schedules. The C control ran after all Rust phases, with two warm-ups and nine rotated timed runs per input. Across 78 Rust processes all 10,296 returned factorizations matched both independently certified prime factors. Both Rust routes used MPQS on every call. Brent restarts and final exhaustive fallback occurred zero times. All 1,188 timed C outputs matched, with zero FLINT fallbacks. [Runner and checks](replication.py) · [Established C control harness](external_control.rs)

The timing source for each scalar or one-number result is the per-input Rust `Instant` interval. For C the control reports its own single-input internal timer. Per-input medians feed the equally weighted panel mean. The paired Rust direct-to-residue ratio was 0.984878 with a pointwise 95% bootstrap interval of 0.977976–0.991383. The interval resamples inputs with replacement 5,000 times and holds the observed within-input medians fixed. Batch throughput uses the internal elapsed time for the whole batch, including worker setup and joins. There were three process repetitions on one 18-core Apple M5 Max under normal macOS scheduling, and the C control ran in a separate phase. [Summary procedure](replication_report.py)

## Reproduction

Use the generic CPU release build and vectorization flags from the primary protocol. The runner accepts existing binaries and writes new raw timing files. Choose a fresh output directory. The external control is a separate executable.

```sh
s=factorization/rust104
mkdir -p "$REP_OUT"
python3 -B "$s/inputs.py" "$LIBPARI" --replication > "$REP_OUT/replication_inputs.tsv"
rustc --edition=2024 -O "$s/external_control.rs" -o "$REP_OUT/external-control"
python3 -B "$s/replication.py" "$FROZEN_RUST" "$REP_OUT/replication_inputs.tsv" \
  "$REP_OUT" "$REP_OUT/external-control" "$NATIVE_BENCH"
python3 -B "$s/replication_report.py" "$REP_OUT"
```
