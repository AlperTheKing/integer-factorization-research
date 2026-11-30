# Factoring through the maximal integer power

For a positive integer, write $n=b^e$ with the largest possible exponent. Its full prime factorization follows by factoring the smaller integer $b$ and multiplying all multiplicities by $e$. The scalar Rust implementation tests possible exponents using small-prime valuations, modular nonresidues and exact integer roots. The exact identity also gives an input-only choice between factoring implementations. Residue sieving and near-linear classification of powers are established algorithms. [Mathematical arguments and prior work](theory.md) · [Rust algorithm, proof and correctness checks](rust.md)

The Rust filter obtains nine residues modulo odd prime squares from one word-sized remainder and can certify $e=1$ immediately from a valuation of one. A second Rust implementation uses GMP's perfect-power predicate. The native alternatives use PARI's maximal decomposition and recursive FLINT power detection. Each complete solver runs the same A4 v2 prime-expected implementation on every distinct output factor, including small primes, and reconstructs the original product. The per-test false-acceptance bound for a fixed composite is 2⁻¹²⁸. The benchmark's independent PARI labels are proven primes. [Native interfaces and validation](native.md) · [A4 release and adapter](../reference104/pairproof/README.md)

A follow-up also recovers a small unknown multiplier from the residue classes of high powers. Its largest reproducible gain on randomly chosen exponents was on a small prime also dividing the base: **1.97× and 3.02×** over the fastest bounded small-prime control in resident processes, with all factors verified. Direct PARI led the fresh-process comparison. [Divisor recovery, controls, and limits](residue_results.md)

## Exact powers and ordinary inputs

On 64 ordinary 64–112-bit inputs from each of two panels, the Rust stage alone averaged 0.125 and 0.122 µs. Native PARI's stage, including representation conversion, took 1.525 and 1.747 µs. For the *whole factorization*, native full PARI took 419.59 and 441.30 µs while Rust followed by FLINT took 566.59 and 604.43 µs. On the 24 wider powers per panel, Rust followed by FLINT took 43.39 and 41.04 µs, versus 317.46 and 259.07 µs for direct FLINT, and 44.69 and 41.78 µs with the native PARI power stage and identical FLINT factorizer. For products of two distinct prime powers with exponents differing by one, direct PARI took 234.74 and 228.18 µs, compared with 3,510.89 and 3,441.39 µs for the Rust stage followed by FLINT. [Population and protocol](protocol.md) · [First panel](first_summary.tsv) · [Independent repeat](repeat_summary.tsv)

## Selecting the full factorizer from the exponent

The resulting rule sends $n$ to full PARI if the maximal exponent is one. For higher exponents it sends the primitive base to full FLINT. Four power recognizers use exactly this rule. The following are mean complete times on two additional disjoint panels, with one worker and five rotations per input. The last column gives the matched router using PARI for the power-recognition stage. Each pair of numbers gives the two panels in order.

| Input family | Measured per panel | Direct FLINT, µs | Direct PARI, µs | Rust choice, µs | Native PARI stage, same choice, µs |
|---|---:|---:|---:|---:|---:|
| 64–112-bit ordinary mixture | 64 | 611.20 / 619.03 | 500.55 / 419.02 | 502.12 / 418.38 | 501.26 / 419.95 |
| 64–112-bit powers | 48 | 17.53 / 18.86 | 31.79 / 31.88 | 15.35 / 15.91 | 15.87 / 16.64 |
| Powers of a 23-bit prime or a 17- by 23-bit prime product | 24 | 367.58 / 252.86 | 243.78 / 239.38 | 46.26 / 39.93 | 45.66 / 40.42 |
| Large products with two exponents differing by one | 12 | 3,980.46 / 3,218.46 | 227.77 / 232.58 | 230.61 / 233.86 | 247.29 / 247.87 |

The small ordinary mixture contains equal numbers of uniform integers, primes, equal-width semiprimes and neighbors of squares. The two wider groups target 256, 1024 and 2048 bits. In the wider exact-power group the proposed complete solver was 5.27× and 6.00× faster than direct PARI. The matched native-stage solver was faster on the first panel and slower on the second. A universal advantage from the Rust stage has not been established. The synthetic prevalence of exact powers affects the aggregate. For example, only about $3.18\times10^{-20}$ of the uniformly sampled positive 128-bit integers are exact powers. [Design and fixed router](route_protocol.md) · [Paired intervals, first panel](route1_ratios.tsv) · [Paired intervals, second panel](route2_ratios.tsv) · [Exact population counts](theory.md)

With two workers available, the Rust configuration took 46.84 and 39.98 µs on the wide powers. The corresponding one-worker times were 46.26 and 39.93 µs. Native FLINT used its worker pool on some inputs; direct PARI used one execution thread. All four panels combined comprised 592 distinct formal inputs, 148 warm-ups and 35,520 formal complete factorizations with 82,800 final A4 decisions. The corpus widths, share of powers, enabled FLINT proofs, and shared arm64 macOS host limit extrapolation. Times for CPU, separate arithmetic stages, resident process setup and peak RSS are archived. [Whole cost, cap and memory on the third panel](route1_summary.tsv) · [Fourth panel](route2_summary.tsv) · [Observed dispatches](native.md)

## Reproduction

Run these commands from the study directory with the installed GMP, FLINT, PARI and A4 builds specified in the manifests. Paths for the benchmark host are in the Python build and data scripts. The releases, compiler options and executable hashes are recorded. The pinned executables reproduce historical timings on this host; restaging on a different system requires new manifests.

~~~sh
python3 -B rust_build.py
python3 -B driver_build.py
python3 -B rust_check.py
python3 -B panel.py
python3 -B bench.py freeze
python3 -B bench.py first
python3 -B bench.py repeat
python3 -B analysis.py first repeat
python3 -B hybrid_build.py
python3 -B route_study.py generate
python3 -B route_study.py freeze
python3 -B route_study.py route1
python3 -B route_study.py route2
python3 -B route_analysis.py route1 route2
~~~
