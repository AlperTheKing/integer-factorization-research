# Sharing parity columns across two workers

On eight fresh balanced 120-bit inputs, two workers reduced the bounded matrices in **574.10 µs** on average. A single global elimination with the same singleton deletion took **593.09 µs**. The paired ratio was **1.033** (95% input-bootstrap interval 1.019–1.048). The six schedules agreed on every coordinate at which nullity increased, including all 687 increments across these inputs. They also reproduced each first productive coordinate and each of the five misses. [Fresh timings](shard-fresh-times.tsv) · [Paired summary](shard-fresh-summary.tsv) · [Independent rank and product witnesses](fresh-rank.tsv)

## Exact two-worker reduction

Every input row has its physical coordinate, its parity columns and one binary tag. The tag is supplied by an independent verifier using the known prime factors. Its sum over a dependency indicates whether the two CRT square-root signs differ. The code accepts the same tagged rows in every arm. The known factors and the bounded-sieve frames are used to prepare this matrix, outside the clock. [Matrix export](shard_input.py) · [CRT calculation](sign_check.py)

Split the input by polynomial slope when it contains two slopes. Otherwise split the original ordered row list at its middle. Discover which columns occur in both parts. Each worker gives its private columns priority over the shared columns during forward elimination and emits the rows whose private coordinates reduce to zero. Store the original physical coordinate of the row that generated each emission. Merge the two emission streams in coordinate order and eliminate the shared columns. The two-worker version runs one part on the calling thread, runs the other on a spawned thread, and joins it before the merge. [Scalar Rust implementation](shard.rs)

For any prefix, a local pivot row has a private leading column absent from all earlier pivot leading columns in its part. Earlier pivot rows have zero in every column above their own lead. In a dependence, choosing the greatest selected local leading column forces its coefficient to vanish because neither the other part nor an emitted row can cancel it. Local reductions use only earlier rows and preserve the tag by the same XOR. After both parts reduce, dependencies of any prefix therefore correspond to dependencies among its emitted shared rows. This preserves the nullity at every coordinate and the first prefix containing a productive dependency. A global column that occurs once cannot contribute to any dependence. Repeating this deletion before partitioning also preserves every earlier dependency. Privatization and deletion use the entire supplied matrix as lookahead.

## Measurements

Each data row below is the mean over the per-input medians of 12 rotations. Every rotation ran six arms serially. The table gives the three arms with global singleton deletion. All timed arms pay for discovering and remapping their columns, building the bases and producing the ordered nullity-increase coordinates. The split arms additionally pay for ownership discovery, local reduction and merging. Parallel times include thread launch and join. The input stream and supplied CRT bits are ready in memory. Machine-wide idle time was unmeasured. [Archived summary](shard-summary.tsv) · [Archived raw observations](shard-times.tsv) · [Summary and independent ledger checks](shard_summary.py)

| Panel | Inputs | Raw rows | Rows after singleton deletion | Emissions to shared stage | Misses | Global one worker, µs | Split one worker, µs | Split two workers, µs | Global / two, paired 95% |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Archived 80 bit | 8 | 25,568 | 9,744 | 7,851 | 0 | 368.35 | 373.72 | 390.77 | 0.943 (0.934–0.950) |
| Archived 120 bit | 8 | 36,891 | 18,248 | 11,833 | 1 | 868.19 | 886.14 | 850.99 | 1.020 (0.987–1.047) |
| Fresh 120 bit | 8 | 33,608 | 13,316 | 8,787 | 5 | 593.09 | 597.91 | 574.10 | 1.033 (1.019–1.048) |

The fresh matrix without singleton deletion took 790.07 µs with direct global elimination and 668.50 µs with two workers. Removing singleton rows first makes both faster. With the split representation held fixed, the second worker improved the fresh peeled phase by 1.041× (1.030–1.050). Across six fresh-panel process launches per arm, the median peak resident size was 12.25 MiB for global singleton deletion and 12.34 MiB for two workers with singleton deletion. These process peaks include input parsing, storage and the complete matrix run. [Fresh process measurements](shard-fresh-rss.tsv) · [Peak measurement driver](shard_rss.py)

The Rust test enumerates all subsets of eight-row matrices with interleaved and contiguous shards, and verifies every schedule against the resulting prefix kernel. The real-data check compares the complete list of nullity-increase coordinates with direct elimination. An independent integer witness calculation checks the aggregate nullity and first productive position for each modulus. These timings describe one matrix stage. A complete factorizer also pays for collecting relations, constructing a usable dependency witness, recovering and checking factors, and handling the misses.

## Reproduction

Run from this directory. The timing build used one or two scalar arm64 workers with generic CPU targeting and LLVM loop and SLP vectorization disabled.

~~~sh
rustc --edition=2021 -C opt-level=3 -C target-cpu=generic -C no-vectorize-loops -C no-vectorize-slp --test shard.rs -o /tmp/asal-shard-tests
/tmp/asal-shard-tests
rustc --edition=2021 -C opt-level=3 -C target-cpu=generic -C no-vectorize-loops -C no-vectorize-slp shard.rs -o /tmp/asal-shard
rustc --edition=2021 -C opt-level=3 bounded.rs -o /tmp/asal-bounded
python3 -B shard_input.py /tmp/asal-bounded /tmp/asal-shard-archive.txt
python3 -B shard_input.py /tmp/asal-bounded /tmp/asal-shard-fresh.txt --holdout .
/tmp/asal-shard 12 < /tmp/asal-shard-archive.txt > /tmp/asal-shard-archive.tsv
/tmp/asal-shard 12 < /tmp/asal-shard-fresh.txt > /tmp/asal-shard-fresh.tsv
python3 shard_summary.py /tmp/asal-shard-archive.tsv groups.tsv
python3 shard_summary.py /tmp/asal-shard-fresh.tsv fresh-rank.tsv
python3 shard_rss.py /tmp/asal-shard /tmp/asal-shard-fresh.txt fresh-rank.tsv
~~~
