# Independent family-size comparison at 198, 200 and 206 bits

On 18 new balanced products, the default-optimization VO208 build using eight primes in its leading coefficient averaged **323.575 ms** per complete factorization, compared with **331.082 ms** for nine. The eight-prime setting had the lower median on 14 of 18 inputs. The preregistered ratio of mean times (nine/eight) was **1.02320**, with a paired 95% interval of 1.01595–1.03048. Both configurations used the same native object and one-exterior bound of 104 times the largest factor-base prime. The earlier 12-input grid selected eight primes in its scalar build and included only nine in its default-optimization build. [Frozen comparison](protocol.md) · [Earlier comparison](../bench/README.md) · [Per-input medians](medians.tsv)

| Complete one-worker setting | 198 bits, ms | 200 bits, ms | 206 bits, ms | Pooled mean, ms | Pooled CPU, ms | Peak RSS, MiB |
|---|---:|---:|---:|---:|---:|---:|
| VO eight primes, default optimization | 245.400 | 272.092 | 453.234 | **323.575** | 323.314 | 24.422 |
| VO nine primes, default optimization | 250.184 | 278.628 | 464.434 | 331.082 | 330.809 | 24.531 |
| VO eight primes, scalar | 266.230 | 295.571 | 484.148 | 348.650 | 348.371 | 24.406 |
| VO nine primes, scalar | 268.171 | 298.771 | 491.859 | 352.934 | 352.654 | 24.516 |
| Prior Rust nine-prime root cache | 294.761 | 321.673 | 511.448 | 375.961 | 375.629 | 20.469 |

Each width has six scored inputs across two seeds. The scalar nine/eight time ratio was 1.01229 (1.00560–1.01905), with eight ahead on 14 inputs. At 198 bits its six-input interval included one. Allowing the C compiler's normal vectorization at fixed degree eight reduced mean time by 7.19%, from 348.650 to 323.575 ms. The Rust root-cache implementation used less memory than VO in this test. Its pooled time divided by VO's default-optimization eight-prime time was 1.16190 (1.13591–1.18887). These cross-implementation times include their different arithmetic, root setup and relation handling. The paired change of degree in each VO build holds the other implementation choices fixed. [Summary with CPU and memory](summary.tsv) · [By-width and pooled paired intervals](ratios.tsv) · [Root-cache source and independent tests](../../../reference104/family_yield/README.md)

Each method received the same 18 scored products of two equal-width primes, with three complete calls per product. Six additional disjoint warm-ups were used. The Rust common driver reconstructed the exact product and made two A4 v2 checks at the 2⁻¹²⁸ target inside the clock. All 270 scored calls and 90 warm-ups agreed with the prime labels and completed without a retry diagnostic. FLINT independently proved all 48 labels. Among 39,054 distinct numeric factor labels from the preceding benchmark and the pinned earlier input/panel manifests, zero were shared. The per-input figure is the median of three rotations. The summary averages these medians with equal weight. The intervals use 10,000 paired resamples of input medians, separately within each three-input seed and width cell. The peak is the largest whole-process RSS for that arm, including libraries, startup and warm-up. The outer block clocks include startup, warm-up, the three scored calls and process exit. [Input manifest](inputs.tsv) · [Label audit](input_check.json) · [Complete call times](calls.tsv.gz) · [Process records](blocks.tsv) · [Original receipts](receipts.jsonl.gz)

The C arithmetic is the same source-matched VO snapshot for both builds. Scalar disables automatic loop and SLP vectorization. The default-optimization build enables normal compiler choices. The Rust fixture adapter is scalar in both cases. It accepts only the 24 fixed products and invokes the public VO parameter API. All prime-label comparisons occur after the per-input timing. The common A4 and reference provider binaries are pinned to the earlier comparisons. [Build fingerprints](build.json) · [Binary and driver fingerprints](pins.json) · [Fixed adapter build](build.py)

To reproduce on macOS, supply the pinned C source, GMP and FLINT, the earlier common Rust runner, and the root-cache provider. FAMILY_BUILDS names the directory containing the latter two. FAMILY_TRANSFER_BUILD defaults to the family-order-transfer-fixture subdirectory within it. Run the input audit against a checkout that contains the pinned historical commit.

```sh
python3 -B fixtures.py > /tmp/family-order-transfer-inputs.tsv
cmp inputs.tsv /tmp/family-order-transfer-inputs.tsv
python3 -B check_inputs.py "$RESEARCH_CHECKOUT"
python3 -B build.py "$VO_SOURCE" "$FAMILY_TRANSFER_BUILD" "$GMP_PREFIX" > build.json
python3 -B measure.py
python3 -B analyze.py
```
