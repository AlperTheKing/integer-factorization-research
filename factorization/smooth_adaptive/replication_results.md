# Independent replication of the two-worker overlap policy

With all factoring, verification and scheduling binaries unchanged, **160 new products** took **41.75 µs** on the routed solver using two-worker overlap, compared with **45.23 µs** under the same cap with sequential verification. The ratio was **1.083×** (paired 95% interval **1.076–1.090**), reproducing the preceding panel's 1.079× (1.072–1.086). On the new sample the elapsed-time reduction was **7.69%**. Both policies used the same primality target and returned complete multiplicities. [Frozen replication design](replication_protocol.md) · [Previous panel](overlap_results.md) · [Full replication ratios](replication_ratios.tsv)

| Implementation | Cap and verification | Complete, µs | Extraction, µs | Verification attribution, µs | Process CPU, µs | Peak MiB |
|---|---|---:|---:|---:|---:|---:|
| Routed | One, serial | 44.95 | 7.65 | 32.31 | 44.69 | 4.20 |
| Carry | One, serial | 45.29 | 7.81 | 32.37 | 45.06 | 3.81 |
| Routed | Two, serial | 45.23 | 7.69 | 32.47 | 44.87 | 4.23 |
| Routed | Two, overlap24 | 41.75 | 7.84 | 28.39 | 50.52 | 4.23 |
| Carry | Two, overlap24 | **41.62** | 7.89 | 28.32 | 50.33 | 3.81 |

Each duration is the mean of the 160 within-input medians over five rotations. Peak RSS is the highest of five complete resident blocks. Relative to the routed one-worker endpoint, the two-worker overlapping endpoint improved whole-input latency by a factor of 1.077 (1.070–1.084). Against sequential verification at the same cap it used **12.59% more process CPU**. For archived carry the one-worker serial to two-worker overlap ratio was 1.088 (1.082–1.094). With overlap on both extractors the carry time divided by routed was **0.997** (0.992–1.002); the relative ranking of those two complete configurations remains unresolved. [Complete times, setup and RSS](replication_summary.tsv) · [Per-block resources](replication_blocks.tsv)

| Input family | Inputs | Routed serial / overlap, cap two | Paired 95% interval | Inputs favoring overlap |
|---|---:|---:|---:|---:|
| Broad smooth | 40 | 1.028× | 1.018–1.038 | 21/40 |
| Sparse smooth | 40 | 0.977× | 0.967–0.985 | 6/40 |
| Prime residual | 40 | **1.222×** | **1.196–1.249** | 34/40 |
| Composite residual | 40 | 0.976× | 0.969–0.983 | 8/40 |

The prime-residual class supplied the largest gain, as it did on the earlier panel. The sparse and composite-residual classes favored serial verification. Across the prespecified equally weighted population, 69/160 individual five-run medians favored overlap; larger absolute changes on expensive inputs lowered the overall mean. The intervals resample inputs within seed, width and family on this machine. [Width and family comparisons](replication_ratios.tsv)

The 25 resident blocks completed **4,000 measured requests and 1,000 warm-ups**. Their verified outputs accounted for **255,825 measured and 64,475 warm-up genuine A4 decisions**, including 1,000 and 250 expected composite-residual rejections respectively. Every returned factor list and multiplicity agreed with the independently proved constructor labels and reconstructed its exact input. All 200 generated moduli and 150 non-basis generating primes are disjoint from the 1,000 moduli and 750 non-basis primes of the previous five panels. [Input exclusion audit](replication_panel.json) · [Frozen binary hashes](replication_pins.json) · [Run-level outputs](replication_calls.tsv.gz)
