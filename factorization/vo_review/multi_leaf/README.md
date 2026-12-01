# How much can a sieve save by keeping the first factorization alive?

On 24 balanced three- and four-prime products of exactly 130 bits, VO208's existing sieve distinguished **every prime factor** after its first proper split, using **0–10 additional polynomials**. A live Rust partition routine attached to the original C engine reached the same complete factorizations. In an interleaved test its full times were within a few percent of ordinary recursive VO. On four-prime inputs, stock general-policy TIFA finished the complete job several times faster than either VO version. [Paired timing of the retained sieve](retained/README.md) · [Established implementations](reference/README.md)

| Fixed source panel | Three primes | Four primes |
|---|---:|---:|
| Distinct 130-bit inputs | 12 | 12 |
| Median polynomials to first proper split | 706.5 | 592 |
| Median additional polynomials for every prime | 2 | 3 |
| Largest additional polynomial count | 8 | 10 |
| Further tested dependencies, range | 1–3 | 2–7 |
| Direct full default VO, paired experiment | 2.989 ms | 2.980 ms |
| Continued full VO, same experiment | 2.960 ms | 2.911 ms |
| Stock / continued ratio, paired 95% interval | 0.999–1.020 | 0.992–1.056 |

Each time averages input medians of eight calls per implementation. All computations used one factor worker. Result transfer, product reconstruction and A4 on all leaves are included. In a separate interleaved reference run, stock TIFA averaged **0.560 ms** on the four-prime inputs. VO needed **2.607 ms** just to find one divisor without A4 leaf testing. Changing only the work after that first split leaves the dominant cost on these inputs untouched. The difference between first-divisor and complete times is a measurement from different API calls. [First-split and full controls](reference/summary.tsv)

## Confirmation on another 24 products

The stopping rule and limits were frozen before generating eight new products of each multiplicity. On each semiprime, the retained experiment stopped at the first proper split. On three-prime inputs the paired 95% interval for stock / retained time was **0.990–1.017**. On four-prime inputs retention finished sooner than stock VO on eight out of eight, but TIFA finished sooner than both on every input. These results give no reason to replace stock VO on balanced semiprimes or to choose the retained variant over TIFA on the sampled four-prime class.

| Prime factors | Stock full default VO | Continued VO | General TIFA | Serial msiqs |
|---|---:|---:|---:|---:|
| 2 | 2.897 ms | 2.909 ms | 3.870 ms | 3.448 ms |
| 3 | 2.671 ms | 2.661 ms | 3.511 ms | 3.212 ms |
| 4 | 2.980 ms | 2.797 ms | 0.600 ms | 3.479 ms |

Each confirmation input was timed four times per method on the same machine, with one factor worker. Separate memory runs on the original 24 fixtures measured peak process RSS growth over an A4-warmed baseline of 7.86–7.94 MiB for retained VO, 8.33–8.34 MiB for default VO, and 1.50–1.58 MiB for TIFA. These differences include code and touched allocator pages. [Confirmation protocol, uncertainty and timings](confirm/README.md) · [Memory method and raw rows](reference/README.md)

## What the square congruences reveal

For odd squarefree $N$ and unit roots $X,Y$ with $X^2=Y^2\pmod N$, the prime divisors of $N$ fall into two groups according to whether $X=Y$ or $X=-Y$ at that prime. The gcd of $X-Y$ with each unresolved block separates the groups. With several congruences, two primes remain together precisely when all their signs agree. No product of the observed congruences can separate such a pair. Distinct sign columns therefore certify that the *same* sieve has already supplied a complete partition.

We checked this criterion independently in two ways on **607 tested dependencies**. The Rust verifier formed the observed sign span using the known prime labels. Python refined integer blocks by gcd without giving the refinement function any prime labels, then compared the predicted and actual partitions at every prefix. For every input, the first proper divisor and ten native work counters matched a separate unmodified VO run. In all 24 cases the bounded observer reached the cap of 24 additional dependency tests. The earlier step at which the complete partition appeared is reported individually. [Per-input partitions](partitions.tsv) · [Native square congruences](observed/dependencies.tsv) · [Work counters](observed/work.tsv)

Of the twelve four-prime inputs, the first split isolated one prime eight times and divided the primes into two pairs four times. Eleven inputs reached binary sign rank three by the time all four primes were separated. Input 20 reached complete separation already at rank two. The supplementary calculation classifies all normalized binary sign subspaces for three and four primes and checks exact random-draw probabilities by exhaustive enumeration. It also explains why, under the usual size-only recursive QS model, improving only work after the first split has a diminishing asymptotic return on balanced fixed-multiplicity products. [Derivation, finite census and model assumptions](theory.md)

Using several congruences to refine the same partition is established practice. In the pinned msiqs source, the incremental solver explicitly continues from a partial partition until the leaves are prime or its collection limit is reached. The separate msiqs run returned all the prime factors in one top-level call on every input here. The empirical question is what an implementation that currently returns early gains by retaining the sieve. [msiqs incremental solver](https://github.com/danaj/msiqs/blob/9aae19efead320e4848464997c29c5fea3baaef4/siqs.c#L5874) · [Observed partitions](reference/partition.tsv)

## Reproduction

The two seeded groups contain products with prime widths 43, 43, 44 and 32, 32, 33, 33. Each label was proved prime by FLINT before benchmarking. The native source is an external hash-pinned build dependency. The observer works on a temporary copy. The build and timing of the retained variant and the separate established references are described in their linked directories. [Protocol](protocol.md) · [Fixture manifest](inputs.tsv)

```sh
python3 -B fixtures.py > inputs.tsv
python3 -B capture.py --source "$VO_SOURCE"
rustc --edition=2021 -C opt-level=2 -C target-cpu=generic -C no-vectorize-loops -C no-vectorize-slp signs.rs -o /tmp/vo-signs
/tmp/vo-signs --census > census.tsv
python3 -B check.py /tmp/vo-signs
```
