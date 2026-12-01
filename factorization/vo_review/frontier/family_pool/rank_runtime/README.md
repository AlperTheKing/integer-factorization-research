# Single-input parity rank with shared polynomial families

Compressing the exterior columns reduced the mean serial time to find the rank of the stored matrix from **95.979 to 74.661 µs**, across eight archived 130-bit inputs. On the full eligible matrices it reduced the time from **234.562 to 183.469 µs**. Assigning complete polynomial families to two or four real workers and merging their bases took longer than serial elimination at these matrix sizes. These times cover whole-matrix GF(2) rank, with the sign treated as an ordinary parity column. The replay carries no factor labels, CRT tags, dependency reconstruction or factor extraction.

## Exterior-column contraction

Every archived row has a short factor-base parity vector $b$, and either no exterior column or exactly one exterior label $e$. For each nonempty label class retain one representative $(b_e,e)$. XORing that representative into each additional row in the class produces $(b+b_e,0)$. Plain base rows and these differences generate the kernel of the projection onto the exterior coordinates. Representatives have distinct unit images, so the whole rank equals the number of distinct exterior labels plus the rank of the base-only rows.

The same identity applies to local worker summaries. Merge their base pivots and keep one representative of each exterior label. Each additional representative for that label contributes one more base-only difference. This is the ordinary single-large-prime matching step expressed as binary row operations. It gives an exact representation of the original span. A check that normalizes every source row with its final representative and reduces it through the final base pivots returned zero for every matrix and method. All 16 ranks matched the previously archived references. [Original ranks for two inputs](../../full_rank.tsv) · [Other six](../../confirmation_rank.tsv)

## Creating workers for each matrix

Mean of eight input medians in µs, with 12 interleaved runs per input and arm. The unified representation packs every parity column into the same binary vector. The split representation uses exterior representatives and a shorter dense base vector. Each worker visits rows from families whose zero-based family ID reduces to its worker index. The caller computes worker 0 and merges the returned summaries. A single job uses at most the stated worker count. Concurrent worker creation, join, basis allocation and destruction are timed.

| Rows | Unified 1 | Unified 2 | Unified 4 | Split 1 | Split 2 | Split 4 |
|---|---:|---:|---:|---:|---:|---:|
| Stored | 95.979 | 138.701 | 165.419 | 74.661 | 122.940 | 155.344 |
| All eligible | 234.562 | 286.083 | 319.086 | 183.469 | 238.539 | 301.425 |

Fresh process peak RSS across all 16 matrices was 3.672 MiB for the unified serial representation and 2.875–2.906 MiB for the split serial representation. Two isolated runs per method include binary decoding, the Rust executable, input matrix, pivot storage, allocator, workers and scratch. [Raw times](calls.tsv.gz) · [Timing summary](summary.tsv) · [Process peaks in bytes](rss.tsv)

## Keeping workers resident and grouping by exterior label

The second experiment starts workers ahead of measurement. The caller and up to three resident workers read the same matrix in RAM. Each worker pays for scanning and assigning its rows. Family partitioning can produce several representatives of the same exterior label. With the owner partition, exterior label $e$ is always assigned to worker $(e-1)\bmod W$ using its one-based dense index. Base-only rows retain the family assignment. Merging the owner summaries can move each representative once without producing another base difference. Family and owner runs share the same code for transferring individual pivots and representatives.

In the family partition, 698 and 1,102 additional stored-row representatives collided across the eight inputs for two and four workers, respectively. On all eligible rows those counts were 1,435 and 2,330. The owner partition removed every such collision. It performs the corresponding local row differences while building its worker summaries. [Partition counts and loads by input](routing.tsv)

| Rows | Serial | Family 2 | Owner 2 | Family 4 | Owner 4 |
|---|---:|---:|---:|---:|---:|
| Stored | 85.786 | 97.513 | 104.687 | 109.109 | 112.391 |
| All eligible | 224.232 | 240.547 | 236.495 | 255.443 | 255.307 |

Each cell here uses 10 interleaved runs per input, in µs. Channel dispatch, row scans, basis construction, receipt, merge and destruction are charged. The serial control ran in the same process with the other workers idle. Separate RSS runs created only the chosen number of workers. For four workers, whole-process peaks were 3.531–3.547 MiB for family assignment and 3.453–3.484 MiB for owner assignment. The first and second experiments used separate clocks and runs. Comparisons within each table share a serial control. [Raw times](resident_calls.tsv.gz) · [Summary](resident_summary.tsv) · [RSS](resident_rss.tsv)

## Reproduction

The archive contains 13,332 stored rows and 19,844 eligible rows over eight whole traces. The release clock covers rank in memory. Converting the published signed exponent records into the compact binary matrices took **133.889 ms** for all 16 matrices (2,389,056 bytes), including Python startup and disk I/O. The initial load and conversion into each kernel's in-memory layout precede its timers. Both binaries used Rust's generic CPU target with loop and SLP vectorization disabled on macOS arm64. System-wide quiet and core affinity were uncontrolled. No complete factorization time can be inferred from this replay. [Input digests and compiler flags](receipt.json) · [Matrix packing](pack.py) · [Rust computation](rank.rs) · [Resident workers](resident.rs)

```sh
python3 -B bench.py --build /tmp/family-rank --out .
python3 -B resident.py --build /tmp/family-rank --out .
```
