# Testing order bases from live sieve rows

On 132 fresh, balanced, independently generated products of two primes, probing the divisors of 16 near-square rows averaged **215.514 µs** per complete factorization. The identical TIFA fallback used directly averaged **196.514 µs**. All 19,403 divisor tests missed, so TIFA finished all 132 inputs. A selected small row in the certificate does yield a factor with the probe. The branch remains experimental. [Mathematical construction and applicable bounds](product_relations.md) · [Rust stage](divisor_rows.rs) · [Full single-thread results](divisor-summary.tsv)

## The finite input-only algorithm

Use the 16 integers from $\lfloor\sqrt{N}\rfloor+1$ upward. Check $\gcd(x,N)$ and take $Q=x^2-N$. Write $Q=S R$ where $S$ contains **all** powers of primes up to 127 and $R$ has no such divisor. For every $B\mid S$, the integer $Q/B$ supplies the complementary factor of the sieve residual. Test the signed gcds of $x^e$ and $B^e$ using a single gcd of the product of differences of squares. When the batch gcd equals $N$, resolve its individual terms and both signs. Modular powers of the small primes are cached for this input, and multiplication supplies all divisor powers. The new method uses $e=\operatorname{oddpart}(N-1)$. The producer sees only $N$. No factor labels, vector instructions specific to the host, or worker threads enter the probe. [Scalar implementation](divisor_rows.rs)

Every completed factorization includes all input-dependent setup, any speculative search, fallback when needed, a FLINT primality proof for each returned factor, and a multiplication check. The driver separately matches the two answers to the PARI-certified labels. Four products at each width from 72 through 104 bits came from new seeds 713287 and 713311. Ten rotations per input balanced the positions of all five methods. The statistic is the mean of the per-input medians. The paired interval for direct TIFA time divided by probe time, resampling inputs within bit widths, is **0.90724–0.91621** (95%). All arms run in a warm shared process in this comparison. [Frozen seeds, order and hashes](divisor-freeze.json) · [Inputs](divisor-inputs.tsv) · [Calls](divisor-calls.tsv.gz)

| Scalar method followed by the same retained TIFA fallback | µs per completed product | Divisor tests before fallback | Inputs split before fallback |
|---|---:|---:|---:|
| Direct fallback | 196.514 | 0 | — |
| Same row divisors, unpowered signed gcds | 203.447 | 19,403 | 0 |
| Input-derived exponent, only $B=1$ | 208.507 | 2,112 | 0 |
| Input-derived exponent, all row divisors | 215.514 | 19,403 | 0 |
| Smooth exponent $\operatorname{lcm}(1,\ldots,64)$, all row divisors | 219.630 | 19,403 | 0 |

An independent Python verifier uses ordinary arbitrary-precision powers for the two separate signs. It matched all counters on all 6,600 timed calls. On the separate selected row $N=23711$, $x=741$, exactly one of the eight admitted divisors, $B=10$, splits at the input-derived exponent. The two signs give 131 and 181, while the batch gcd gives $N$. That position is outside the 16-position schedule on this small input. [Independent verifier](divisor_verify.py) · [Selected row and simpler methods](quartet_witness.md)

## Separate comparator and memory run

The same executable was also run in five block rotations with four different library configurations. Each block warmed its process before measurement, validated every result and charged the same per-input primality and product checks. The candidate uses retained TIFA on misses. Both TIFA libraries receive the same trained grid. Source revisions and build commands are documented with the reference suite. These figures come from a separate run from the five-arm per-input rotation above. [Reference builds](../../reference104/hybrid_range.md) · [Raw calls](divisor-ref-calls.tsv.gz) · [Process memory](divisor-ref-rss.tsv)

| Engine | µs per completed product | Median process peak, bytes |
|---|---:|---:|
| Retained TIFA | 215.533 | 6,160,384 |
| Stock TIFA | 233.981 | 6,111,232 |
| Candidate with retained TIFA fallback | 236.908 | 6,258,688 |
| Embedded msiqs | 304.681 | 4,767,744 |
| Mainline msiqs | 305.394 | 4,833,280 |

The largest divisor list in the probe had 480 Montgomery residues of 16 bytes each. The process peaks also include the binary, dynamic libraries, fallback and allocator. [Block-run summary](divisor-ref-summary.tsv)

## Parallel throughput

Distributing the same 132 independent products across four one-thread processes gave the following medians of four runs. Batch wall time includes process startup, input/output and Python-side validation. The four-process speed ratios describe throughput on this machine. No within-integer parallelization was tested for this stage. [All batch observations](divisor-throughput.tsv)

| Engine | One process, ms/batch | Four processes, ms/batch | Four-process speed ratio |
|---|---:|---:|---:|
| Retained TIFA | 35.680 | 18.196 | 1.96× |
| Candidate with retained TIFA fallback | 37.962 | 19.778 | 1.92× |

## Reproduction

Use the macOS arm64 reference build, trained SIQS grid, Rust and PARI/GP. In this directory run the commands below with WIDE pointing to the output of the existing wide-range build, GRID to its retained siqs.tuning file, and OUT to a fresh directory. Set GP to the gp executable when it is outside PATH. The primary timer is the native Mach monotonic clock. Rust used the generic CPU target with loop and SLP vectorization disabled. The machine was shared and the reference sequence used resident libraries. [Build dependencies](solver.md) · [Study runner](divisor_study.py) · [Block and memory runner](divisor_references.py)

~~~sh
python3 -B divisor_study.py freeze "$WIDE" "$GRID" "$OUT"
python3 -B divisor_study.py single "$WIDE" "$GRID" "$OUT"
python3 -B divisor_study.py parallel "$WIDE" "$GRID" "$OUT"
python3 -B divisor_verify.py "$OUT"
python3 -B divisor_references.py "$WIDE" "$GRID" "$OUT"
python3 -B bridge_ceiling.py | cmp - bridge-ceiling.tsv
~~~
