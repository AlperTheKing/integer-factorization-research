# Four-way resident and multi-process tests of the 156-bit SIQS switch

On the second independent 64-input panel of balanced 128–192-bit semiprimes, the frozen selector completed a full factorization in **60.868 ms**. Its ratios versus always choosing embedded and mainline msiqs were **1.00168×** (paired 95% interval 0.99979–1.00361) and **1.00574×** (1.00370–1.00777). The first comparison leaves the ordering against embedded msiqs unresolved on this mixture. Direct SIQS-first TIFA took 66.030 ms and the selector was 1.08481× as fast (1.04625–1.12655). [Resident summary](sieve_dispatch-summary.tsv) · [64 certified inputs](sieve_switch-repeat-inputs.tsv) · [Original switch training](sieve_switch.md)

| Input subset | Inputs | SIQS-first TIFA, ms | Mainline msiqs, ms | Embedded msiqs, ms | Frozen selector, ms |
|---|---:|---:|---:|---:|---:|
| 128, 144 and 152 bits | 24 | 7.342 | 8.364 | 8.332 | 7.345 |
| 160, 168, 176, 184 and 192 bits | 40 | 101.242 | 92.929 | 92.553 | 92.981 |
| Equal count per sampled width | 64 | 66.030 | 61.217 | 60.970 | 60.868 |

The unchanged Rust cutoff selects SIQS-first TIFA below 156 bits and mainline msiqs from 156 bits onward. Below 156 the selector was 1.1344× as fast as embedded msiqs (1.0961–1.1707). Above the cutoff the embedded implementation was faster, with an embedded-time / selector-time ratio of 0.99539 (0.99448–0.99633). At those same upper widths direct mainline and the selector call the identical native factoring function. Their control ratio was 0.99944 (0.99829–1.00056). The corresponding lower-width identical-engine control for direct TIFA was 0.99962 (0.99830–1.00094). The two native controls make small timing effects measurable. The upper-width difference suggests an embedded branch for a separately validated policy. [Per-width estimates and win counts](sieve_dispatch-summary.tsv) · [Pinned upstream embedded msiqs](https://github.com/danaj/msiqs/blob/9aae19efead320e4848464997c29c5fea3baaef4/embedded/README.md)

All four services received only the modulus. The SIQS-first branch applies its fixed TIFA input policy. Each input visited all services consecutively inside one resident single-thread process. Four Williams orders balanced within-input positions and immediate predecessors. The study used every order for every input and shuffled the inputs independently each round. It retained the previously frozen 156-bit selector, native libraries, shared exact FLINT primality and product checks, ordering of returned factors and complete fallback policy. The published factors served as independent labels. All **1,024 timed calls** returned the expected prime pairs directly. Each reported time is the mean of per-input medians; 4,000 paired input resamples stratified by bit width supplied the intervals. These four-way measurements reuse the second panel, whose mainline-only result was known before this experiment. [Actual factors, route, fallback flag and times](sieve_dispatch-calls.tsv.gz) · [Pinned inputs, binaries and rotation](sieve_dispatch-freeze.json) · [Runner and verification](sieve_dispatch.py)

For peak resident memory, each default service loaded only the shared libraries required for its route. Three separate one-worker processes per method consumed the entire 64-input panel. The median process peaks were 27.812 MiB for SIQS-first TIFA, 11.641 MiB for mainline msiqs, 11.469 MiB for embedded msiqs and 12.547 MiB for the selector. These peaks include the executable, native dynamic libraries and working data. All 768 memory-run results matched both labels. [Individual whole-process memory samples](sieve_dispatch-rss.tsv)

## What a different upper branch would have cost on the recorded calls

After inspecting the four-way results, we assembled a **post hoc counterfactual** using direct SIQS-first TIFA times below 156 bits and direct embedded msiqs times at and above 156. Its estimated mean on these 64 inputs was 60.599 ms, versus 60.970 ms for always using embedded, a ratio of **1.00612×** (paired 95% interval 1.00440–1.00784). The calculation uses four within-input observations of each direct component. At the upper widths it deliberately reuses the identical embedded observations on both sides. This particular selector still requires a direct test with the branch paid on new inputs. The interval describes resampling the observed cases conditional on this retrospectively chosen policy. [Reconstruction and interval](sieve_dispatch-posthoc.tsv) · [Calculation from measured calls](sieve_dispatch_posthoc.py)

## Whole batches with one and six workers

For each of the two confirmation seeds, IDs 0 and 1 at every width supplied four distinct inputs per width, **32 total**. One or six fresh single-threaded processes received the same whole batch. Every method used the same load estimates from the frozen fitting panel, taking the smaller training mean of the two original engines at each width. The scheduler put the longest predicted jobs first onto the least-loaded worker. Each replicate permuted tied inputs with the same seed for all four arms. Eight rounds balanced arm order and worker count. The parent timed the assignment, process creation, input transport, solving, output collection and exit. It checked every output against both labels after timing. These measurements concern independent integers across workers. [Frozen input identities and schedule](sieve_dispatch-batch-freeze.json) · [Every whole-batch time](sieve_dispatch-batch-runs.tsv) · [Per-worker loads](sieve_dispatch-batch-shards.tsv)

| Engine | One worker, inputs/s | Six workers, inputs/s | Six / one |
|---|---:|---:|---:|
| SIQS-first TIFA | 15.18 | 67.99 | 4.480× |
| Mainline msiqs | 16.35 | 77.86 | 4.762× |
| Embedded msiqs | 16.40 | 79.70 | 4.859× |
| Frozen selector | 16.45 | 77.65 | **4.719×** (4.660–4.901) |

At six workers the selector's throughput relative to SIQS-first TIFA was 1.142× (1.094–1.182). Against mainline msiqs it was 0.9973× (0.9879–1.0166), and against embedded msiqs it was 0.9743× (0.9564–1.0383). The fastest point estimate on this batch was embedded msiqs. Timing uncertainty includes parity with either msiqs edition. Intervals resample the eight paired rounds on these same inputs, so they describe timing repeatability. All 2,048 returned factorizations were correct without fallback. [Rates and paired intervals](sieve_dispatch-batch-summary.tsv) · [Batch factor ledger](sieve_dispatch-batch-factors.tsv.gz)

## Reproduction

Use the wide build that supplied the original embedded msiqs binary and the unchanged libraries and panels from the frozen 156-bit experiment. The new runner verifies their hashes. The resident program loads all three factoring libraries. For the separate one- and six-worker and memory measurements, every child loads only the libraries needed by its selected policy. Use an empty output directory. [Original build and archived fit](sieve_switch.md) · [Wide-build instructions](hybrid_range.md) · [Whole-batch procedure](sieve_dispatch_batch.py)

~~~sh
for action in freeze measure summary rss; do
  python3 -B sieve_dispatch.py "$action" "$wide" "$package" "$first" "$second" "$out" || exit
done
for action in freeze measure summary; do
  python3 -B sieve_dispatch_batch.py "$action" "$wide" "$package" "$first" "$second" "$out" || exit
done
python3 -B sieve_dispatch_posthoc.py "$out/sieve_dispatch-calls.tsv.gz" "$out/sieve_dispatch-posthoc.tsv"
~~~
