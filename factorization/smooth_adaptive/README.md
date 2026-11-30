# Adaptive multiplicities and complete prime factor output

The same integer can contain many different small primes or many copies of just a few. This study measures the cost of discovering every multiplicity, factoring any remaining cofactor, checking every distinct output prime with A4 v2, and multiplying the prime powers to verify the answer. The timed inputs range from 256 to 8192 bits and have either a completely 997-smooth factorization, one additional prime, or two additional primes. The products with two additional primes exercise the general residual fallback. Neither the prime alphabet of a particular input nor its remaining cofactor is supplied to the solver. [Population, timings and selection rule](protocol.md)

Every measured method calls the same A4 v2 release in prime-expected mode with fresh randomness and a false-acceptance bound of 2⁻¹²⁸ for each fixed composite tested. The factorization is probabilistic when any factor receives a probable-prime verdict. PARI independently proves the benchmark labels outside the timed calls. [A4 release, adapter and build instructions](../reference104/pairproof/README.md) · [Decision entry point](../reference104/pairproof/a4_bridge.c)

Two disjoint 160-input comparisons measured the effect of checking known small primes while the caller processes the remaining cofactor. Under a two-worker cap, the routed solver’s mean complete time fell from **44.91 to 41.63 µs** in the first comparison and from **45.23 to 41.75 µs** in the replication. With that schedule, the earlier carry extraction method averaged **41.74 and 41.62 µs**, respectively. Both paired intervals for the difference between extractors included a tie. [First comparison](overlap_results.md) · [Frozen replication](replication_results.md)

## Recovering a cofactor from its end limbs

Suppose the factor search has already determined a product D of odd prime powers dividing an odd input X. Multiplying the low limb of X by the product of the inverse factors gives the exact low limb of X/D. If a conservative bound on D proves X/D fits in one limb, this already determines the full remaining quotient. An extension encloses D between two outward-rounded multiples of the same power of two. When the two ends imply the same high quotient word, it combines that word with the known low word. This can avoid both constructing D and dividing X by D. It still has to discover the factors and pay for maintaining the enclosure. Exact bidirectional division and factorization over a known prime basis have extensive prior literature. [Proof, error bounds and prior art](theory.md) · [Rust interval arithmetic](interval.rs) · [Five scalar and same-input parallel methods](kernel.rs)

The production serial code was replayed on all 320 measured inputs in the first two panels. The low-word test alone finished 260 residuals and required 60 full divisions. With the high-word test, 40 additional residuals were recovered and 20 still required full division. The independent oracle included input sizes and ambiguous intervals outside those observed in the benchmark. [Actual branch counts](kernel_routes.tsv) · [Independent arithmetic oracle](theory_check.py)

## Two independent 160-input comparisons

The first panel selected the preceding carry method as the fastest established control and a Rust selector between existing square and carry methods as the fastest of the five candidates on both the complete clock and the extraction clock. The second panel fixed those choices in advance. With one worker the complete means were **45.33 µs for carry**, **57.71 µs for the selector**, **75.85 µs for the low-word method**, **75.91 µs for the interval method**, and **206.99 µs for direct full FLINT**. The selector's bounded extraction alone took 19.80 µs against 7.78 µs for carry. The interval method's reduced count of full divisions did not produce a detectable overall one-worker speedup over the low-word method (ratio 0.9993, paired 95% interval 0.9967–1.0020). [Selection record](selection.json) · [Confirmation costs by input class](confirmation_summary.tsv) · [Paired intervals](confirmation_ratios.tsv)

With two workers available, ordinary carry used one computing worker and averaged 45.68 µs. The selector used the two-worker extraction path and averaged 70.79 µs. Its reference-to-candidate complete-time ratio was 0.645 (0.635–0.656). Full FLINT proves primality internally, then its output receives the same required external A4 checks as every competing method. Comparisons against the strongest bounded control therefore address a different question from comparisons against full FLINT. [Reference implementations](ref_methods.md) · [Independent full-factor driver](driver.c) · [Raw observations](confirmation_calls.tsv.gz)

## Combining the computation across two workers

On a third set of 160 inputs, two workers returned partial prime exponents and bounds for disjoint prime sets. Combining the bounds lets the parent compute the residual once. Compared with deriving two residuals and then combining them, the changed implementation reduced mean extraction time from 33.63 to 31.92 µs, and complete time from 74.64 to 73.47 µs. Serial carry still completed in 44.47 µs on the same inputs and budget. [Product-bound composition](merge_math.md) · [Paired comparison and intervals](merge_results.md)

## Selecting a method from the integer

The fourth panel comprises 160 new formal integers. The final Rust rule uses the interval method through 512 bits. From 513 through 2048 bits it probes twelve published primes and uses that method when it finds at least three hits. All other cases use carry. This switch uses the operand, charges for the probe, and fixes its thresholds before the independent panel. The single-worker mean for the complete task was 44.40 µs versus 45.04 µs for carry, a 1.0146× ratio (1.0098–1.0195). The corresponding extraction times were 7.63 and 7.85 µs. Peak RSS was 4.23 versus 3.83 MiB, and measured process setup was 2.36 versus 1.75 ms. Full FLINT followed by A4 took 226.75 µs, which includes FLINT's own general-purpose proof and factoring pipeline. The matched carry comparison gives the incremental gain on the studied population. [Input-only policy and hypotheses](end_protocol.md) · [Costs and peak memory](end_summary.tsv) · [Unadjusted paired intervals](end_ratios.tsv)

Before timing the fourth panel, its first draw failed the large-prime disjointness check. The generator was rerun with the same seeds and with previously used large primes excluded at sampling time. Only the corrected manifest entered the timing run. The generation script records the original digest, and the frozen measurement configuration identifies the corrected one. [Generator and exclusion check](end_bench.py) · [Frozen fourth-panel hashes](end_pins.json)

Extending the exact scaled-residue table from 64 to 128 limbs improved the 8192-bit interval method's extraction clock by a factor of 1.0117 (1.0097–1.0135). It still performed worse than carry on those numbers. Distributing the A4 checks of small primes between two workers when at least 40 were present gave the routed solver 44.50 µs of complete time, against 44.49 µs when keeping verification serial under the same budget. CPU time increased from 44.21 to 49.01 µs. The full wall time is the relevant measure when judging this schedule. [Verification design and thread-safety audit](a4_parallel.md) · [All fourth-panel observations](end_calls.tsv.gz)

Removing the entire extraction interval from each observed one-worker call, while charging the remaining work exactly as measured, would bring the routed mean down to 36.79 µs, a conditional ceiling of 1.207×. It places a limit on changes to this particular extraction stage under this workload and output requirement. The bound does not apply to other distributions or changes that also reduce the remaining work. [Counterfactual calculation by width and family](extraction_bound.tsv)

## Processing the cofactor while verifying known small primes

The fifth panel tests moving all small-prime A4 checks to one helper when there is a remaining factor and at least 24 different small primes. The caller tests the remaining cofactor, factors it with FLINT if composite, and checks its large factors. Without an eligible residual case, the preceding 40-prime verification rule applies. Every call to the supplied A4 entry point and the final exact product check are retained. A separate replay observed actual overlap on every one of the 52 eligible routed requests. [Implementation, concurrent-call and error-path checks](a4_overlap.md) · [Predeclared test](overlap_protocol.md)

| Scheduling / factoring policy | One worker, µs | Two-worker cap, µs |
|---|---:|---:|
| Routed extraction and serial A4 | 44.74 | 44.91 |
| Routed extraction, split small checks at 40 | — | 45.12 |
| Routed extraction, overlap the residual work | — | 41.63 |
| Existing carry, overlap the residual work | — | 41.74 |
| Direct full FLINT, overlap the large-factor checks | — | 238.03 |

Against routed extraction with serial validation under the same cap, the time ratio was **1.079×** (paired 95% interval 1.072–1.086). It was 1.208× on the single-extra-prime family, 1.031× on broad smooth products, 0.972× on sparse products and 0.981× on the two-extra-prime family. Only 73 of the 160 individual medians favored the new schedule over serial verification. The mean benefits from larger absolute savings on the slower inputs. The new schedule used 50.26 µs of process CPU per input, against 44.56 µs for serial verification, with peak process RSS of 4.22 and 4.25 MiB. Under identical verification, the carry/routed complete-time ratio was 1.0028× (0.9983–1.0077). The sample comprises 40 inputs per family. [All intervals](overlap_ratios.tsv) · [Observed branch and overlap spans](overlap_ledger.tsv.gz)

An independent sixth panel used the same five input widths, four families and frozen binaries. Mean complete time for serial and overlapping verification under a two-worker cap was 45.23 and 41.75 µs, a ratio of 1.083× (paired 95% interval 1.076–1.090). The largest gain was again on products with one additional prime (1.222×). The same schedule on the established carry extractor took 41.62 µs. Its ratio to routed extraction was 0.997× (0.992–1.002). Process CPU time for the routed solver rose from 44.87 to 50.52 µs. The peak RSS for both schedules was 4.23 MiB. [Replication protocol](replication_protocol.md) · [Paired ratios and input classes](replication_ratios.tsv)

Across six disjoint panels the timed methods issued **4,308,930 A4 decisions in 67,200 formal requests** on 960 distinct formal inputs. The six panels also contained 240 distinct warm-up products. An independent audit recomputes the products and per-input median means, verifies all result hashes and A4 call counts, and proves all 1,068 different prime labels with PARI. The experiment used generic scalar Rust builds and common GMP arithmetic on one nonexclusive arm64 macOS machine. [Audit results](audit.json) · [Executable audit](check_results.py)

## Reproduction

On the benchmark host, the earlier pinned GMP, FLINT, PARI and A4 installations are used by the scripts. Build the reference and Rust providers, run their correctness tests, and compile the common driver before timing. The time spent on per-input arithmetic and verification is charged on every request. The setup columns measure process-level construction of the tables plus library loading. Peak RSS is reported per process and includes libraries and allocator state. The two worker settings concern a single input, and each output includes multiplicity. [Reference builds](ref_build.json) · [Rust build](kernel_build.json) · [Driver and input pins](measurement_pins.json)

```sh
python3 -B ref_build.py
python3 -B kernel_build.py
python3 -B ref_check.py
python3 -B kernel_check.py
python3 -B panel.py
python3 -B study.py build
python3 -B study.py discovery
python3 -B analysis.py discovery
python3 -B study.py confirmation
python3 -B analysis.py confirmation
```

The merged-certificate and verification follow-ups have their own frozen corpora, builds and runners. To try the input-only solver with serial A4 on the benchmark host, first run `python3 -B routed_build.py`. This example factors 3⁴·5²·1009. The last output field lists each prime in hexadecimal and each exponent in decimal.

```sh
work=/private/tmp/smooth-adaptive
python3 -c 'print(format(3**4 * 5**2 * 1009, "x"))' |
  "$work/driver" "$work/libsa_routed.dylib" "$work/libsa_ref.dylib" \
  /private/tmp/pairproof-a4-01/liba4pair.dylib k 5 1
```
