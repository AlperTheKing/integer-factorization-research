# Factoring a small multiplier times an unknown power

Consider $n=s b^k$ with an unknown multiplier $2\le s<2^{28}$, base $b\ge2$ and exponent $k\ge2$. The input is the integer $n$ alone. Removing the right divisor can turn a large factorization into an exact integer root and a much smaller factorization. For example, if $n=s(pq)^k$ with distinct primes, extracting $s$ leaves the base $pq$ to factor. A generic first divisor can instead expose $p$ and leave $s q^k$.

For each trial degree $e$, compute $n$ modulo a word-sized modulus $M$. If $e\mid k$ and $n$ is a unit modulo $M$, then $s\bmod M$ belongs to the coset obtained by multiplying $n$ by the subgroup of invertible $e$-th powers. A table enumerates the possible representatives up to the bound. Additional prime residues screen candidates before exact integer divisibility and an exact root check. A prime common to a table modulus and $n$ can also furnish a proper divisor. The dispatcher tries the bounded search on inputs of at least 192 bits after an exact-power screen. It finishes all unresolved pieces, merges prime multiplicities and runs prime-first A4 v2 once per distinct output prime. Each timed method must return identical factors and pass exact product reconstruction. The experimental labels use independently proved primes. [Wheel construction and proof](broad_image.md) · [Scalar Rust search](broad_image.rs) · [Fixed complete solvers](broad_sequence.md)

The fast full schedule covers 108 of the 127 degrees from 2 through 128. On the prespecified uniform range 5 through 96 it covers 78 of 92. These counts follow from the selected divisors of the exponent. They do not specify how often a uniformly sampled integer has the required factorization. The two initial search schedules use 557,790 bytes of static arrays and at most 1,054 or 31,444 candidate positions. The larger schedule uses at most 51 large-input word reductions before checking candidates. An extension tries 18 further prime degrees on a miss. This guarantees a proper divisor whenever $k$ has a prime divisor at most 127, including every $2\le k\le128$, with a combined worst-case allowance of 798,872 candidate positions. Independently checked exact-root and nonunit cases include the largest eligible prime multiplier and the first prime above the bound. [Original schedule](broad_image_build.json) · [Extension proof and scope](complete.md) · [Edge oracle](complete_check.json) · [Operation definitions](broad_trace.md)

## Populations and controls

Panels E and F each contain 72 formal and 36 warm-up integers in nine families. Their primary family has a 21-, 23-, 25- or 27-bit prime multiplier and a base that is the product of independently drawn 31- and 33-bit primes. Other families include composite multipliers, multipliers above the search bound, high prime exponents and uniformly sampled 192–204-bit integers. Resident timings include parsing the hexadecimal integer, factorization, A4 and product reconstruction. The driver records the time before printing the result. An independent new-process comparison includes startup and teardown. The scalar Rust builds have no added vector instructions. Native GMP, PARI and FLINT use the installed implementations. [Panel design and seeds](broad_protocol.md) · [Conventional search arms](wide_reference.md) · [Fair offline table handling](mapped_prime.md)

## Measurements

### Covering the missed exponents

The 18-wheel extension was chosen from the arithmetic schedules before G/H timing. On **all 64 formal inputs** it returned the exact multiplier, as the finite coverage argument predicts. All four methods in this comparison produced identical full results, including 2,304 formal A4 checks in 768 requests. On the same 32-input panels, wide Brent was the fastest conventional arm of the earlier ten-method trial. Stock PARI's squarefree kernel was a further structure-aware comparator. Dividing this kernel by its gcd with the complementary factor identifies the product of primes of multiplicity one. It therefore recovers the same multiplier throughout this family. [Comparison protocol](completion_protocol.md) · [Squarefree-kernel identity and implementation](core_reference.md)

| Mean complete factorization, one worker | G, 32 inputs | H, 32 inputs |
|---|---:|---:|
| Extended modular search | **0.335 ms** | **0.390 ms** |
| Original full search then Brent | 0.416 ms | 1.658 ms |
| Stock Brent, two attempts at 8,192 | 20.678 ms | 15.370 ms |
| PARI squarefree kernel and completion | 45.988 ms | 51.631 ms |
| Wide Brent / extended search, paired 95% interval | **61.64×** [35.34, 94.57] | **39.39×** [26.68, 54.33] |

The extended search itself took 46.6 and 63.8 µs per input. Its gain over the original policy was 1.24× (0.996–1.54) and 4.25× (1.15–8.67). On the E/F repeat populations, the added wheels raised mean latency on above-bound multipliers from 321.21 to 322.91 ms and from 283.82 to 286.40 ms. High prime exponents gave opposite rankings, at 4.07 versus 11.77 ms on E and 17.13 versus 15.62 ms on F. Uniform 192–204-bit inputs changed by less than 0.2% in either direction. [G times](completion_g_summary.tsv) · [H times](completion_h_summary.tsv) · [G paired intervals](completion_g_ratios.tsv) · [H paired intervals](completion_h_ratios.tsv) · [E stress timings](completion_e_summary.tsv) · [F stress timings](completion_f_summary.tsv)

On a prespecified subset of 16 G/H integers, an additional trial compared full stock FLINT and a 28-bit FLINT smooth-factor search that passed its unresolved component into full FLINT. Each process warmed up on the same integer before the individual request. The external request clock includes IPC. The two panel means were **0.509/0.538 ms** for the extended algorithm, **208.581/139.577 ms** for direct FLINT, and **128.444/118.551 ms** for the smooth-factor strategy. The extended algorithm had the lowest median on all 16 integers. All 144 calls finished within two seconds and returned the independently verified prime vectors, with 432 A4 checks. Wide Brent above remains a substantially faster conventional competitor on this family. [Additional FLINT protocol](flint_subset.md) · [G observations](flint_subset_g_summary.tsv) · [H observations](flint_subset_h_summary.tsv)

### Independent 64-input confirmation

Two more panels each supplied 32 new integers from the primary family, eight per multiplier width. The binary identities and input generation were fixed before either panel ran. The original full search recovered 30 of 32 multipliers directly on G and 26 of 32 on H. With bounded Brent after a miss its complete times were 0.416 and 1.648 ms. Stock Brent at 8,192 was the fastest conventional arm at 20.636 and 15.369 ms. The complete-time ratios, **49.60×** (24.33–90.66) and **9.33×** (3.69–37.84), show how strongly the original design depends on the sampled exponents. PARI direct took 45.71 and 51.77 ms. Precomputed mapped 28-bit prefix search took 72.59 and 75.40 ms. [G/H design, scope and matched controls](confirm_protocol.md) · [G paired intervals](g_ratios.tsv) · [H paired intervals](h_ratios.tsv)

### Two nine-family panels

On the primary 31- by 33-bit base family, the full schedule followed by bounded Brent took **0.352 ms on E and 0.685 ms on F** per complete factorization with one worker. The fastest conventional controls in the prespecified roster took **12.030 ms** (eight-curve ECM) and **13.839 ms** (Brent with two attempts at 8,192). The paired latency ratios were **34.15×** (95% interval 17.39–55.87) and **20.21×** (6.29–57.48). Each estimate covers eight inputs and three rotations. The standalone version using the same modular search and going directly to the usual fallback after a miss was quicker on both panels at 0.350 and 0.582 ms. At a two-worker cap the full-Brent ratios against the fastest conventional control were 24.64× and 20.43×. [E times and resources](e_summary.tsv) · [F times and resources](f_summary.tsv) · [E paired intervals](e_ratios.tsv) · [F paired intervals](f_ratios.tsv)

| Complete mean time in ms, one worker | E, full then Brent | E, fastest earlier or conventional control | F, full then Brent | F, fastest earlier or conventional control |
|---|---:|---|---:|---|
| Primary family | 0.352 | 12.030 ECM | 0.685 | 13.839 wider Brent |
| Composite multiplier | 0.564 | 0.311 small primorial then Brent | 0.412 | 0.411 small primorial then Brent |
| Multiplier above 28 bits | 325.46 | 206.87 wider Brent | 284.87 | 187.26 wider Brent |
| Uniformly sampled, 192–204 bits | 121.92 | 121.37 original Brent | 283.70 | 283.07 ECM |
| Equal-weight nine-family mixture | 51.24 | 45.25 wider Brent | 65.10 | 61.50 wider Brent |

The standalone modular search recovered the primary multiplier directly on eight E and six F inputs, exactly matching which sampled exponents the finite schedule covered. It needed an average of **18.25 and 19.75** large-integer divisibility checks and **1.125 and 0.875** exact root tests on these two groups. Across both mixed panels the audit checked 12,096 formal complete results and 125,748 A4 calls. The intervals quantify resampling of the numbers within each of the four multiplier widths. The selected fastest comparator and the many concurrent statistical comparisons have no multiplicity adjustment. [Direct hits by theorem and family](coverage.tsv) · [Instrumented arithmetic counts](broad_trace_summary.tsv) · [E output audit](e_audit.json) · [F output audit](f_audit.json)

### Earlier 20-bit and post-Brent searches

Trying the cheaper 20-bit modular search before Brent reduced complete latency by 2.6% and 5.1% over Brent alone in two seven-family mixtures. In two subsequent panels, using the multiplicity of a returned divisor improved the 21–27-bit multiplier class by 1.89× and 1.24× against the original sequence. An additional stock Brent search on the smaller residual won one of those two comparisons. These experiments motivated direct recovery at the wider bound. [First four panels, exact identities and paired estimates](sequence_results.md)

### Startup and table costs

The original 28-bit tables regenerated in **0.193 s**, with **37.7 MiB** peak process RSS. The additional 18 wheels have 221,140 bytes of arrays. The conventional six-level primorial file contains 51,632,240 bytes. It took 5.262 s to generate once, with 280.5 MiB peak process RSS. The mapped controls open the same reusable file across requests. On the two representative primary-family inputs, the original full-Brent policy averaged 10.21 ms from process launch through exit, against 53.73 ms for direct PARI, 165.84 ms for mapped prefixes, and 156.99 ms for mapped whole gcd. These eight-case external-clock comparisons use a warm operating-system file cache, with two inputs per family. [CRT generation costs](precompute.json) · [Additional wheel arrays](complete_build.json) · [Primorial generation](mapped_prime_generation.json) · [Cold results](cold_summary.tsv) · [All 120 process receipts](cold_calls.tsv.gz)

For the original full-Brent sequence, completing the entire 72-input mixed batches with four independent workers raised throughput from 19.67 to 45.59 inputs/s on E (2.32×) and from 14.87 to 38.15 inputs/s on F (2.57×). Sum of worker peak memory at four processes was 68.73 and 66.58 MiB. The formal clock starts after the worker warm-ups and ends after every answer has arrived and all workers exit. [E batch measurements](batch_e/batch_summary.tsv) · [F batch measurements](batch_f/batch_summary.tsv)

For the **extended schedule** on the 64 primary G/H inputs, allowing two workers on one number changed mean latency from 334.0 to 334.7 µs on G and from 392.5 to 389.2 µs on H. Processing separate numbers concurrently gave a larger gain. One, two and four independent workers completed respectively **2,821 / 4,567 / 6,987 numbers/s** on G and **2,444 / 4,209 / 7,037 numbers/s** on H. Four-worker speedup was 2.48× and 2.88× relative to one worker. Peak memory summed across four processes was at most 35.32 MiB. The latency and queue trials included 8,640 formal A4 checks. The three-rotation queue intervals condition on the fixed input batches. [Parallel protocol](parallel_confirmation.md) · [Single-input latency](parallel_latency.tsv) · [Independent throughput](parallel_throughput.tsv) · [Paired ratios](parallel_ratios.tsv)

## Published approaches and scope

Bach and Sorenson used modular sieves for perfect-power testing. Harvey and Hittmeir find all power divisors for a specified degree. Peralta and Okamoto, and later Mulder, studied related integers through elliptic curves and squarefree decomposition. Mulder’s squarefree-kernel method is especially relevant on the even-degree inputs. Its full class-group implementation and the lattice methods have no head-to-head timings here. The measured ratios apply to the named implementations, public input classes and machine. Scientific priority for this particular bounded-modulus schedule remains open. [Comparison of the underlying problems and primary references](related_work.md)

## Reproduction

The recorded timings use a 64-bit arm64 macOS host, a scalar Rust build with vectorization disabled, and the library versions in the individual build receipts. The source tables regenerate from the mathematical schedules. Historical manifests identify the exact local executables and datasets. For a new environment keep the historical receipts and collect new manifests in a separate checkout. The long prime-product file is generated locally. [Released A4 v2 source used for factor checks](https://github.com/AlperTheKing/fast-primality/tree/c2f7a3f89502dad6950535a50326cb00618bf7d9/speedup/anchor4/v2) · [Base driver and A4 dependencies](../power_decomposition/README.md#reproduction) · [Native probe and driver build](../power_decomposition/residue_results.md#reproduction)

After building the linked base driver, probes and single-engine PARI, the study builds run in this order from this directory.

~~~sh
python3 -B sequence_build.py
python3 -B valuation_build.py
python3 -B refined_build.py
python3 -B residual_brent_build.py
python3 -B refined_build.py --stock
python3 -B broad_image_build.py
python3 -B broad_sequence_build.py
python3 -B wide_reference_build.py
python3 -B mapped_prime_build.py build
python3 -B mapped_prime_build.py generate
python3 -B complete_build.py
python3 -B core_reference_build.py
python3 -B flint_smooth28_build.py
~~~

The broad panels, the 64-input confirmation, and the extended-coverage comparison have separate manifests and result files. The raw inputs contain labels for independent auditing. The timed child processes receive only each integer's hexadecimal encoding. [Wide resident runner](broad_run.py) · [Confirmation and stratified analysis](confirm.py) · [Coverage extension comparison](completion_run.py) · [One-request startup cost](cold_protocol.md) · [Independent process throughput](broad_throughput.md)
