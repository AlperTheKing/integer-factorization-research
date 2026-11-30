# Complete factorization with a bounded odd-power projection

A scalar Rust relation generator with an odd-power projection and the standard retained TIFA fallback took **533.7 µs** per complete factorization on 66 balanced products from 72 to 104 bits. Calling the same TIFA library directly took **208.4 µs**. The matched probe with identity exponent took **536.2 µs**. Each probe saw exactly the same eight eligible relations in 270,336 positions and found zero dependencies and zero projected label merges. All 66 inputs therefore went to the fallback for all three probes. No factoring improvement arose from projection on this panel. [Prespecified comparison](solver-freeze.json) · [Full-call times and counters](solver-summary.tsv) · [Every returned factor](solver-calls.tsv.gz)

| Complete solver | Mean µs/input | Added-label identifications | Factors before TIFA | Median peak process MiB |
|---|---:|---:|---:|---:|
| Direct retained TIFA | 208.363 | — | — | 5.56 |
| Probe with exponent 1 | 536.249 | 0 | 0 | 5.77 |
| Probe with exponent 63 | 533.977 | 0 | 0 | 5.61 |
| Probe with exponent 45,045 | 533.677 | 0 | 0 | 5.70 |

The timing difference of a few microseconds between exponents does not measure an algebraic speedup. The three modes produced identical counts and called the same fallback. The interval for direct-TIFA time divided by the exponent-45,045 service time was 0.384–0.397. The code is a bounded trial-division relation probe, and the retained TIFA implementation supplies the complete factoring control. Its relation density limits the inference this benchmark supports. [Peak process memory over three runs per mode](solver-rss.tsv) · [Inputs selected from the original panel](solver-inputs.tsv)

## Rows and extraction

For each multiplier 1, 3, 5 and 190 the collector tries 512 positions on each side of the gap between the floor and ceiling of the square root of the multiplier times the input. It factors the signed difference between the coordinate's square and that product by primes through 97. It keeps an exact residual square or a single residual at most 16,384. The residual may be composite and is tracked as an opaque integer label. Paired prime powers are stored in a known square factor. The sign is an explicit label. This yields rows of the form $x^2=s^2\prod b_i\pmod n$. [Scalar generator and solver](solver.rs)

The probe computes the power of each label that actually appears, removes neutral images, and assigns equal residues to one parity column. When the assignment creates no identification, the probe uses the original roots and labels for linear algebra. Otherwise the left side of a dependency becomes the product of the powered coordinates, and its right side uses the powered known square factors and half of every combined image exponent. The solver verifies the resulting congruence of squares before both gcds. The work for generation, mapping, elimination, attempted extraction, common fallback and exact factor checks is included in time. Neither the generator nor the decision logic has access to either prime factor. [Runner and common certificate checks](solver.c)

The single-row test uses $717^2-190\cdot2701=29\cdot31$. Ordinary parity reduction yields no dependency on that row. The two labels have equal cubes modulo 2701, and the powered row yields 37. This is a positive example of the extra algebraic event. Multiplier 190 in the fixed four-multiplier experiment is the multiplier of this toy example. It was applied unchanged across all 66 ordinary inputs. [Toy and signed-row unit tests](solver.rs)

## Checks and reproduction

The sample contains two archived synthetic semiprimes at every bit width from 72 through 104. Within each width the two lowest (seed, ID) pairs were selected, independent of the measured result. Four Williams orders ensure that every method occupies each within-input timing position once. All four methods ran in the same resident process, with one software thread, the same trained tuning grid and the same retained TIFA library. The Rust compiler used a generic CPU target with both automatic vectorizers disabled. Existing native arithmetic was shared. A separate process for each method consumed the full panel to measure peak RSS. The 1,056 timed calls and 792 RSS-run outputs all matched the certified prime pairs. An independent Python calculation reproduced every retained row count and every image count. It also tested 1,280 full-width product and power vectors against Python integers. [Independent verification](solver_verify.py) · [Benchmark and build](solver_study.py) · [Complete factoring package](../../reference104/hybrid_range.md)

Use the wide native build directory containing the retained library and its compiled-command manifest, the trained TIFA tuning file, and a fresh output directory.

~~~sh
for action in build freeze run rss summary; do
    python3 -B solver_study.py "$action" "$wide" "$grid" "$out" || exit
done
python3 -B solver_verify.py "$out"
~~~
