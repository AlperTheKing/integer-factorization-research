# Concurrent verification of small factors and a residual

On 160 fresh products, the routed solver completed one factorization in **41.63 µs** with overlapping verification at a two-worker cap. Using the same extractor under the same cap, the previous serial verification took **44.91 µs** and the earlier 40-factor parallel rule took **45.12 µs**. Each complete duration includes exact product reconstruction and genuine A4 v2 decisions on all delivered primes. The paired ratios of the two previous times over the new time were **1.079×** (95% interval 1.072–1.086) and **1.084×** (1.078–1.090). [Frozen comparison](overlap_protocol.md) · [Exact overlap rule](overlap_layout.md) · [All paired intervals](overlap_ratios.tsv)

| Factoring implementation | One worker, serial A4 | Two-worker cap, serial A4 | Two workers, guard40 | Two workers, overlap24 |
|---|---:|---:|---:|---:|
| Routed scalar Rust/carry | 44.74 | 44.91 | 45.12 | **41.63** |
| Archived serial carry | 44.89 | 44.85 | 45.07 | **41.74** |
| General FLINT | 238.97 | 240.23 | 240.61 | **238.03** |

Times are mean per-input medians in microseconds, five rotations per product. For each implementation, the first two columns run serial arithmetic for both factoring and verification. The last two use at most one helper for the same number. The fastest prior complete configuration selected independently on the fourth panel was serial routed at each budget. Its one-worker time divided by two-worker routed with the new policy was 1.075× (1.068–1.082). With the new policy on both methods, carry divided by routed was **1.003×** (0.998–1.008). General FLINT divided by routed was 5.718× (4.216–7.307) on this distribution of bounded-prime products and products with the specified residuals. [Arm selection and source pins](overlap_pins.json) · [Measured durations by width and class](overlap_summary.tsv)

For routed, the new configuration used **50.26 µs of process CPU** and reached **4.22 MiB peak RSS**, versus 44.56 µs and 4.25 MiB for serial verification at the same cap. With the old guard40 it used 49.70 µs and 4.23 MiB. With overlap24 its bounded extraction averaged 7.81 µs and its exclusive verification-window attribution was 28.41 µs. The verification timer subtracts fallback elapsed time while accounting for concurrent work; the complete wall clock measures from input handling through verified reconstruction. [Clock definitions](overlap_layout.md) · [Resident block measurements](overlap_blocks.tsv)

## Where the time changed

| Input class, 40 each | Routed serial / overlap24 | Routed guard40 / overlap24 | Concurrent small-factor and residual jobs, of 40 |
|---|---:|---:|---:|
| Broad smooth | 1.031× | 1.006× | 0 |
| Sparse smooth | 0.972× | 1.007× | 0 |
| Prime residual | **1.208×** | **1.207×** | 34 |
| Composite residual | 0.981× | 1.004× | 18 |

For the matched guard40 comparison, the prime-residual ratio had a 95% paired interval of 1.188–1.226 and 38 of the 40 inputs favored the new policy. In the composite-residual class the interval was 0.998–1.011. All 40 sparse inputs kept small factor verification serial. On the entire mixture, the new policy finished sooner than two-worker serial verification on 73/160 inputs and sooner than guard40 on 109/160. The largest absolute savings on expensive inputs account for the improved mean. [Complete per-class ratios and paired win counts](overlap_ratios.tsv)

During a separate routed replay, 76 of the 160 jobs kept all checks on the caller, 32 split the small-factor list and 52 sent all small factors to the helper while the caller processed the tail. All 52 had overlapping measured verification windows. In the 34 scheduled prime-residual cases the intersection averaged 24.52 µs; in the 18 scheduled composite-residual cases it averaged 5.54 µs, including 1.07 µs overlapping the factoring fallback. These figures come from runs with the diagnostic clocks enabled. The 480 separate diagnostic requests include all three solvers. [Assignment and overlap counts](overlap_routes.tsv) · [Per-input helper replay](overlap_ledger.tsv.gz) · [Original span logs](overlap_trace.txt.gz)

All **9,600 formal calls** and **2,400 warm-ups** returned the exact expected list of factors and multiplicities. The formal calls made **612,520 real A4 decisions**, including 1,600 expected composite-tail rejections followed by complete factoring. Warm calls made 153,700 decisions and included 400 expected composite rejections. Every factor label was checked by PARI in the generator. The 200 products and 150 large generating primes are disjoint from all four earlier panels. The paired intervals describe this sample on the comparison machine. [Input/exclusion audit](overlap_panel.json) · [Formal and warm requests](overlap_calls.tsv.gz) · [Independent analysis](overlap_analysis.py)
