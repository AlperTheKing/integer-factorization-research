# Reducing setup and smoothness work in released TIFA 0.5.2

On 132 fresh, balanced 72–104-bit semiprimes the combined library took **205.921 µs** with the general input hint, down from **222.547 µs** in stock TIFA 0.5.2. When both received the balanced-input hint the times were **172.694 and 190.913 µs**. The ratios include the earlier scalar Rust SIQS changes. The two additional changes in this experiment contributed **1.00681×** and **1.00860×** relative to the expanded 0.5.2 package under the respective hints. [Default results](root_product-default-summary.tsv) · [Balanced results](root_product-summary.tsv)

| Mean of per-input median wall times | General hint, µs | Balanced hint, µs |
|---|---:|---:|
| Stock TIFA 0.5.2 | 222.547 | 190.913 |
| Expanded 0.5.2 package | 207.324 | 174.180 |
| Expanded plus weighted smoothness product | 206.962 | 173.754 |
| Expanded plus root-only factor-base product | 205.862 | 173.021 |
| Expanded plus both | 205.921 | 172.694 |
| Stock / combined with 95% paired interval | 1.08074 (1.07309–1.08856) | 1.10550 (1.09610–1.11528) |
| Expanded / combined with 95% paired interval | 1.00681 (1.00516–1.00850) | 1.00860 (1.00692–1.01030) |

The root-only change improved on the expanded baseline under both hints. Adding the weighted test to the root-only variant changed general-hint time by 0.059 µs in the slower direction, with an interval spanning parity. In balanced mode the weighted test saved 0.327 µs on top of the root-only variant. On a preceding fresh panel with different numbers and the same balanced hint, the weighted test alone gave a 1.00682× improvement over expanded. Its isolated ratio in this second panel was 1.00245×. At these effect sizes the exact percentage depends on the inputs and timing session. [First independent panel and rejected fill variant](fill_runs.md)

## Where the changes save work

* SIQS needs the product of the primes in its factor base for candidate screening. Its setup constructs and retains a product tree although that consumer only reads the root. The replacement packs consecutive small factors into machine words and multiplies the resulting words to obtain the same integer. The parent context owns the result during both serial and threaded relation collection. Other product trees used by TIFA retain their original algorithms. [Implementation and validation](root_product.md)
* The weighted product gives extra multiplicity to small primes before screening a one-word odd value. This halves the modular squaring count in the relevant native kernel from six to three. The value's cofactor, including for candidates with residuals larger than one, stays exact. Bernstein records Christine Swart's exponent-reduction observation in section 3. [Derivation and original reference](smooth_power.md)

## Scope and experimental controls

The panel had four PARI-certified prime pairs at every width from 72 through 104 bits, and was disjoint from the earlier manifests. Stock and candidates used the identical trained grid, GMP, scalar C/Rust build policy and macOS host. Both hint settings used the same 132 numbers. For each setting, each of five executables ran in each of five order positions twice. All 13,200 timed calls returned both expected primes through their own factoring path. Confidence intervals are paired, width-stratified, unadjusted input bootstraps from this session. [Frozen settings and ten binaries](root_product-freeze.json) · [Input labels](root_product-inputs.tsv) · [General raw calls](root_product-default-cases.tsv.gz) · [Balanced raw calls](root_product-cases.tsv.gz)

With six fresh processes splitting the 132 **independent inputs**, median batch wall time was 15.976 ms for stock, 15.749 ms for expanded and 15.530 ms for the combined build. One process took 29.812, 27.664 and 27.438 ms respectively. Each measurement includes process setup, transport and exit. The combined library's six-process ratio versus stock was 1.029×. Across four separate process runs the median peak RSS was 4.695 MiB for stock and 4.680 MiB for the combined library. [Batch times](root_product-batches.tsv) · [Throughput](root_product-throughput.tsv) · [Peak memory](root_product-rss.tsv)

For one number at a time, TIFA’s native worker setting gave a different result. With six threads requested for both implementations, stock and combined took 183.028 and 167.685 µs in a separate matched session. The native cap kept 112 inputs on one worker and used two workers for the 20 remaining inputs. On those 20 numbers the combined package took 361.861 µs against 374.599 µs for stock with the same setting. [Native worker counts, timings and actual thread creation](root_threads.md)

The earlier **7.08× in favor of TIFA** compared a standalone Rust MPQS using its own arithmetic and collector to stock TIFA 0.5.1. That comparison established the cost of two complete implementations. The present experiment compares changes inside the same TIFA 0.5.2 engine. A tenfold speedup over stock on the second panel would require about 22.25 µs under the general hint or 19.09 µs under the balanced hint. [Original standalone measurements](../hasse104/tifa.md)

## Reproduction

Build the scalar release and the expanded archive, then build two root-only archives, one from expanded and one with the weighted option. Link the general and balanced drivers to each archive against the matching 0.5.2 headers. The driver sources differ in TIFA's hint. Use the same driver and linking flags for all arms within a hint. The study script freezes binary identities before generating the panel. The checked-fill argument occupies the shared protocol's diagnostic slot and the root-product run uses the independent native product checks documented with its builder. [Root-only builder](root_product_build.py) · [Release and expanded compilation](release052_package.md) · [Scalar timings and worker-batch driver](fill_runs_study.py)

~~~sh
python3 -B root_product_build.py "$stock052" "$expanded" "$driver_balanced" "$gmp" "$flint" "$mpfr" "$root"
python3 -B root_product_build.py --power8 "$weighted" "$stock052" "$expanded" "$driver_balanced" "$gmp" "$flint" "$mpfr" "$joint"
python3 -B fill_runs_study.py --root-product --default-drivers "$stock_default" "$expanded_default" "$weighted_default" "$root_default" "$joint_default" "$stock_balanced" "$expanded_balanced" "$weighted/service" "$root/service" "$joint/service" "$fill/checked" "$grid/siqs.tuning" "$libpari" "$prefix"
~~~
