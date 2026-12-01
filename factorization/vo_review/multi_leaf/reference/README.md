# Complete single-worker references

Default VO led the five complete implementations on the 12 products of three primes, averaging **3.000 ms**. Stock general-policy TIFA led on the 12 products of four primes, **0.560 ms** against **2.998 ms** for default VO. Default VO finished sooner than both TIFA and msiqs on 11 of the 12 triples in their respective paired comparisons. TIFA beat default VO on all 12 quartets. All 480 timed complete outputs matched the FLINT-proved labels. All 1,680 individual A4 checks returned probable-prime status 2. [Inputs and widths](../inputs.tsv) · [Raw calls](calls.tsv) · [Per-panel means](summary.tsv)

| Implementation | Three-prime products, ms | Four-prime products, ms |
|---|---:|---:|
| Full VO default | 3.000 | 2.998 |
| Full VO scalar | 3.113 | 3.094 |
| Complete msiqs | 3.410 | 3.335 |
| TIFA general | 3.475 | 0.560 |
| FLINT | 8.817 | 7.592 |

The clock includes the native call, retrieval and sorting of the full list, exact product reconstruction and A4 on every leaf. Each cell averages twelve input medians from four interleaved repetitions. Each method received the same public product from a fixed lookup table that contains only the integers to be factored. The factor labels were checked after timing. The first input of each class was used to warm the methods before recording measurements. VO retained its two normal contexts. TIFA used its general input hint and FLINT used one thread. The serial msiqs arm used the complete CLI collector. This calls its public partition routine, checks leaves and revisits any smaller composite components. FLINT and TIFA used their available native arithmetic builds. The host was an Apple M5 Max running macOS 27.2.1. Core affinity and total system load were uncontrolled. [Protocol](protocol.md) · [Fixture adapters](bridge.c) · [Library and source digests](build.json)

## First split and prior implementation

The direct default VO208 first-split control returned a proper divisor on all 96 calls. Mean complete split and reconstruction times were **2.752 ms** for triples and **2.607 ms** for quartets. Every triple split into one prime and a product of two. Eight quartets split as one plus three primes, and four as two plus two. The split control omits leaf validation because its output can contain composites. The difference from a complete timing includes A4 and other API work.

A single independent `gmp_siqs` call already returned the complete labelled partition on all 24 inputs. In a separate untimed pass, the original msiqs CLI's own verbose output recorded one bounded incremental dependency search (BIDS) ending in a complete split on each input. Its reported number of intermediate refinements was one on every triple. Ten quartets had two and two quartets had one. It tested between two and eleven dependencies per input. The source retains the basis after a partial split, checks the outstanding components, and continues until all are prime or a budget is reached. Its progress hook can also receive a divisor from polynomial or modular arithmetic, so these aggregate counters alone cannot identify the exact origin of every individual split. [First partitions](partition.tsv) · [Native BIDS counters](bids.tsv) · [Diagnostic reader](bids.py) · [Pinned msiqs code](https://github.com/danaj/msiqs/blob/9aae19efead320e4848464997c29c5fea3baaef4/siqs.c#L5874)

## Memory

Fresh Darwin processes first loaded the same harness, read the fixtures and warmed A4 on the labels from one input of each class. Each then recorded its own peak RSS, initialized exactly one solver, issued the same two warm-up requests, processed all 24 inputs, and closed the solver. The parent measured final whole-process peak RSS with `wait4`. Each method ran twice in reversed process order. A control supplied the known leaves and exercised the same Python reconstruction and A4 checks. The higher working-set figures include the Python process, loaded libraries, allocator and shared checks. Peak growth is the increase in the same process's high-water mark through the final fixture. It can miss allocations that fit under an earlier peak. [Raw bytes for all 14 processes](memory.tsv) · [Memory driver](memory.py)

| Method | Peak growth, MiB | Whole process peak, MiB |
|---|---:|---:|
| Default VO | 8.328–8.344 | 39.422–39.625 |
| Scalar VO | 8.375 | 39.625–39.703 |
| Retained implementation | 7.859–7.938 | 39.172–39.266 |
| msiqs | 0.688–0.719 | 31.938–32.062 |
| TIFA | 1.500–1.578 | 32.828–32.859 |
| FLINT | 2.984–3.172 | 34.125–34.281 |
| Reconstruction and A4 control | 0.031–0.062 | 31.359–31.422 |

## Reproduce

Use the same VO source, FLINT 3.7.0-dev, TIFA 0.5.1 native build, GMP 6.3.0 and serial msiqs checkout as the [earlier 130-bit comparison](../../width130/README.md). The VO scalar build uses clang's `-fno-vectorize -fno-slp-vectorize` in addition to `-O3`. Default VO uses `-O3`. msiqs uses `-O3 -march=native -falign-loops=32 -UPSIQS`. From this directory run the following on macOS.

```sh
python3 -B build.py --out "$BUILD" --vo "$VO_SOURCE" --ms "$MSIQS_SOURCE" --tifa-src "$TIFA_SOURCE" --tifa-build "$TIFA_BUILD" --flint "$FLINT" --gmp "$GMP" > build.json
python3 -B bench.py --build "$BUILD" --a4 "$A4_LIB"
python3 -B bids.py "$BUILD/msiqs.dylib" > bids.tsv
python3 -B memory.py --build "$BUILD" --retained "$RETAINED_LIB" --a4 "$A4_LIB"
```
