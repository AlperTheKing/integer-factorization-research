# A fixed two-sided wheel accelerates a bounded, warm factor-sum search

For 66 fresh products constructed with factor-sum offsets between 2¹⁶ and 2²⁴−1, the fixed two-sided Rust implementation took **5.660 µs** per verified factorization. Our C implementation of the published filtered baby-step/giant-step method took **7.972 µs** in the same service. The ratio was **1.408×** (paired 95% interval **1.363–1.458**). The fixed split won on all 66 inputs. On the previous 66 larger-offset inputs, the ratio was **1.359×** (1.324–1.396), also with 66 input wins. The two methods had the same search window. Splitting residue constraints between lists has prior art in Atkin-style matching; this result measures its transfer to a bounded semiprime search. [Paired results](split_bench-summary.tsv) · [Prior art and derivation](split_literature.md) · [Hittmeir’s semiprime search](https://arxiv.org/abs/2205.10074)

## Fresh, warmed complete calls

Each cell is the mean time in µs over 66 per-input medians. Every policy ran on every class. The ascending policy used a 2¹⁶-position window; all five Rust searches and the C filtered BSGS used 2²⁴ positions. On a miss, every search invoked the same one-thread expanded TIFA package. [Wall times, CPU times, hit counts and miss overhead](split_bench-arms.tsv)

| Policy | Ordinary balanced | Close offset | Larger offset |
|---|---:|---:|---:|
| Direct expanded TIFA | **172.181** | 170.258 | 179.138 |
| Ascending progression-mask search | 174.364 | **0.890** | 182.388 |
| Hittmeir-style filtered BSGS, C | 184.597 | 6.058 | 7.972 |
| Rust fixed, 1,440 on baby side | 187.160 | 7.552 | 9.871 |
| Rust fixed, 1,440 on baby side and 77 on giant side | 181.919 | 4.606 | **5.660** |
| Rust fixed, 1,440 × 77 on baby side | 195.347 | 19.738 | 20.027 |
| Rust adaptive, four one-sided choices | 195.195 | 17.962 | 18.956 |
| Rust adaptive, nine allocations across both sides | 183.315 | 7.017 | 9.353 |

On the larger-offset group, the fixed two-sided choice also beat the matched one-sided Rust control by **1.744×** (1.704–1.788). Putting the same local moduli on the baby side cost **3.538×** as much as splitting them (3.406–3.683). Both comparisons used the same Rust modular arithmetic and hash implementation. The nine-choice predictor beat the four-choice predictor by 2.027× on this group but took 9.353 µs. Its extra choices did not improve the fastest fixed policy in this experiment. [All paired intervals](split_bench-summary.tsv) · [Rust kernels and selector](split.rs)

All the long searches found both constructed groups within their respective complete services. The short ascending search covered all 66 close inputs and none of the 66 larger-offset inputs, as its reach predicts. Only **one** of the 66 ordinary fresh products fell in the long interval; it also fell in the short interval. On the other 65 products, trying the fixed split added an average **10.912 µs** relative to direct TIFA. On the previous ordinary panel, all 66 long searches missed. The size of the gain over general factoring on deliberately bounded inputs therefore depends on how often a workload meets that bound. [Fresh products and exact offsets](split_bench-inputs.tsv) · [Prior products](../results/hyper104-ext-inputs.tsv) · [Population coverage analysis](population.md)

## First call and memory

The C BSGS prepared 267,840 logical table bytes in a median **144 µs**. The fixed Rust split prepared 70,430 bytes in **326 µs**. Median whole-process peak RSS on the warmed 198-input batches was 4.859 MiB for C BSGS and 5.125 MiB for fixed Rust; the common TIFA-only service used 4.625 MiB. Logical table payload and whole-process resident memory measure different costs. [Shared initialization, CPU and RSS](split_bench-setup.tsv)

For a first larger-offset factorization in a freshly launched process, C BSGS averaged **4.311 ms**, fixed two-sided Rust **4.429 ms**, and direct TIFA **4.565 ms**. The first-call sample used both fresh seeds at 72, 88 and 104 bits for each class, with eight orders on each of the six inputs per class. These process wall times include launch, table construction, factorization, output verification in the child and exit, on a running OS. The fresh-process observation has fewer distinct inputs than the warmed comparison. [Cold wall, CPU and RSS by class](split_bench-cold.tsv) · [Every process sample](split_bench-runs.tsv)

## Measurement and reproduction

Two seeds contributed one input per bit width from 72 through 104 to each class on each panel. PARI certified each prime label. The shared C service accepted only hexadecimal products on stdin. It proved both returned word factors with FLINT and multiplied them back using 128-bit arithmetic within the timer; the parent separately compared both output fields to the manifest. Every one of **50,688 warmed** and **1,152 cold** outputs matched its expected primes and the exact interval eligibility, with zero emergency FLINT completions. The warm-up used a disjoint, known out-of-window product on every arm. Timing excluded common parsing and printing in the warmed per-input measurements; both are present in the cold process wall times. The tables average 16-pass per-input medians. The paired uncertainty intervals use 4,000 bootstrap resamples of inputs within each exact width. The five Rust kernels shared the arithmetic base; the incumbent C implementation retained its own arithmetic. [Raw warmed samples](split_bench-cases.tsv.gz) · [Frozen protocol and clock correction](split_bench_protocol.md) · [Frozen hashes](split_bench-freeze.json)

On the measured Apple M5 Max, Rust 1.100.1 used its generic CPU target and disabled loop and SLP vectorization. Clang 21.0.0 used the same vectorization restrictions for the C searches. All arms shared the same expanded TIFA archive, narrow grid, GMP and FLINT binaries. For a replay use absolute paths, a new build directory and a new result prefix. Set `GRID` to the registered table named `siqs.tuning` and `PARI_LIB` to the shared library for label proof. Recompilation can yield new binary hashes; the replay freezes its own build before independently regenerating both fresh seeds. [Build](split_build.py) · [Runner](split_bench.py) · [Tables](split_bench_report.py) · [Expanded TIFA package](../tifa104/fast_library.md)

```sh
python3 split_build.py split.rs "$TIFA_STOCK" "$JOINT_ARCHIVE" "$FLINT_PREFIX" "$GMP_PREFIX" "$MPFR_PREFIX" "$NEW_BUILD"
python3 split_bench.py freeze "$NEW_BUILD/service" split.rs "$JOINT_ARCHIVE" "$GRID" "$PARI_LIB" "$NEW_PREFIX"
python3 split_bench.py generate "$NEW_BUILD/service" split.rs "$JOINT_ARCHIVE" "$GRID" "$PARI_LIB" "$NEW_PREFIX"
python3 split_bench.py run "$NEW_BUILD/service" split.rs "$JOINT_ARCHIVE" "$GRID" "$PARI_LIB" "$NEW_PREFIX"
python3 split_bench_report.py "$NEW_PREFIX"
```
