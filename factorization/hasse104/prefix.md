# Reduced-form enumeration against two scalar factoring kernels

On 29 November 2026 (New York time), the first 1,024 leading coefficients of the direct CM enumeration averaged **677.658 µs**. Complete MPQS and TinySIQS128 factorizations averaged **322.888 µs** and **346.107 µs** on the same 132 inputs. This prefix alone took 2.099 times the complete MPQS average and 1.958 times the complete TinySIQS128 average. All 1,584 timed factorizations returned both certified primes without fallback. [Raw timings](prefix-runs.tsv)

| Product bits | Inputs | CM enumeration prefix, µs | Complete MPQS, µs | Complete TinySIQS128, µs |
|---|---:|---:|---:|---:|
| 72–79 | 32 | 678.026 | 111.057 | 137.786 |
| 80–87 | 32 | 676.365 | 188.215 | 229.792 |
| 88–95 | 32 | 676.631 | 322.199 | 353.281 |
| 96–104 | 36 | 679.393 | 631.504 | 628.295 |
| 100–104 (nested) | 20 | 681.247 | 729.573 | 713.495 |
| 72–104 | 132 | **677.658** | **322.888** | **346.107** |

The prefix exceeded complete MPQS on 118 inputs and complete TinySIQS128 on 121 inputs. On the 100–104-bit subgroup, the prefix by itself finished sooner on average than either full reference. A full CM timing at these widths remains unavailable. Mean per-input median thread CPU times across the full panel were 677.271, 322.894 and 346.126 µs, in table column order. Each prefix run produced the same 49,589 form orbits across the panel. Counting both signs gives 98,980 forms. The independent square-residue enumerator reproduced every orbit and multiplicity.

## Frozen protocol

Use the 132 balanced 72–104-bit semiprimes with seeds 107041 and 107053. Take the first **1,024** positive leading coefficients `a` from the scalar Hilbert class product's reduced-form enumeration. Test every even `b` from zero through `a`, yielding 263,168 candidate pairs per input. Widen `n`, `c` and the gcd arithmetic to `u128`. The timed first step receives only the modulus and returns the complete vector of retained conjugacy orbits in that prefix. The clock includes allocation and population of the vector. The subsequent checksums, freeing the vector, later forms, complex-ball operations and factor recovery all fall outside the prefix clock. [Frozen and certified panel](../reference104/replication-inputs.tsv) · [Full small-input enumeration](class_direct.rs) · [Benchmark and independent check](prefix.rs)

The other two timed calls each return a complete factorization. They use the archived single-thread scalar builds of Kleinjung's classical-scored MPQS and Jacobsen's TinySIQS128. Both cores receive the modulus and their adapters verify both factors. The independent labels serve for validation outside the solver. Both builds disable Clang's loop and SLP vectorizers. The prefix build disables both LLVM vectorizers and uses Rust's default target CPU. The shared native libraries retain their own build configuration. [Native build](../reference104/build_no_vector.sh) · [Kleinjung adapter](../allrelations104/service_bench.c) · [TinySIQS128 adapter](../reference104/tiny_driver.c)

Use six isolated, serial process runs per method. For each round, start with manifest order, reverse on odd rounds, then rotate left by `47 × round` rows. Use every permutation of the three engines once. Per input and engine take the median of six internal wall times, then average the medians with equal input weight. Repeat the summary for thread CPU time. Fix the 96–104-bit and 100–104-bit subgroups in advance. The separate verifier generates both signed `b` through modular square first differences, checks primitivity and the integer discriminant, folds conjugates, then compares the ordered vectors element by element.

## Reproduction on macOS

From the project root, point `BUILDS` to the pinned pair produced by the native build script. The two reference executable SHA-256 digests and the source pins are recorded in the original protocol. The input manifest SHA-256 is `97e815a1d33d31a598a565662ba4d9bc2d86e22ac727ee97c131651fb1a564b9`. [Native protocol and hashes](../reference104/replication-protocol.md)

```sh
rustc --edition=2021 -O -C no-vectorize-loops -C no-vectorize-slp \
  factorization/hasse104/prefix.rs -o /tmp/class-prefix
PANEL=factorization/reference104/replication-inputs.tsv
BUILDS=/private/tmp/asal-reference104-matched-2
/tmp/class-prefix verify "$PANEL" > /tmp/class-prefix-verify.tsv
/tmp/class-prefix bench "$PANEL" "$BUILDS/live/bench" "$BUILDS/tiny-service" \
  > /tmp/class-prefix-runs.tsv
```

The following reduction reproduces each wall-time table cell. Substitute `cpu_ns` for thread CPU time.

```python
import csv
from collections import defaultdict
from statistics import mean, median

times = defaultdict(list)
with open("/tmp/class-prefix-runs.tsv") as source:
    for row in csv.DictReader(source, delimiter="\t"):
        key = int(row["bits"]), row["n_hex"], row["engine"]
        times[key].append(int(row["wall_ns"]))
for lo, hi in [(72, 79), (80, 87), (88, 95), (96, 104), (100, 104), (72, 104)]:
    for engine in ["prefix", "classic", "tiny"]:
        values = [median(v) for (b, n, e), v in times.items() if lo <= b <= hi and e == engine]
        print(lo, hi, engine, f"{mean(values) / 1000:.3f}")
```

## Scope of the comparison

For this loop, the full candidate count is exactly \(A+\lfloor A^2/4\rfloor\), where \(A=\lfloor\sqrt{4n/3}\rfloor\). Sum \(1+\lfloor a/2\rfloor\) for \(1\le a\le A\). The smallest and largest published moduli give approximately \(7.88\times10^{20}\) and \(5.35\times10^{30}\) pairs respectively. These are exact-loop workload estimates expressed to three significant figures. The experiment measures the first 263,168 pairs and gives no measured time for the full CM computation. A different algorithm for class invariants or form enumeration could avoid these pairs.

The two native references directly address this input range. Another relevant implementation, Yamaquasi, documents native 128-bit-word ECM for smaller inputs and SIQS starting at about 80 bits. Its published measurements use a different machine and different inputs. The timed comparison here ranks the two pinned implementations within this panel. [TinySIQS128 upstream](https://github.com/danaj/msiqs/tree/9aae19efead320e4848464997c29c5fea3baaef4/embedded) · [Yamaquasi's algorithms and measurements](https://github.com/remyoudompheng/yamaquasi#available-factoring-algorithms)
