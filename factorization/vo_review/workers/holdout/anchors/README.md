# How many first partial relations must stay available?

On the 18 fresh scored streams, knowing the remaining occurrences of every exterior label reduced the median peak to **1,062 live first records**, compared with **23,757** first records kept for unrestricted online matching. The median per-input ratio was **4.488%**. About **91.65%** of the observed distinct labels appeared only once. Using a compact record layout, the fresh median was **2.097 MiB** for the online payload and **0.094 MiB** for the schedule-aware payload. Including packed frequency entries raised the latter peak to **0.212 MiB**. These figures describe one component of a complete factorization. [Fresh per-stream results, maximizing cuts and hashes](holdout.tsv) · [Verified endpoints](../endpoints.tsv)

| Stream panel | Number | Offline count / online count, min–median–max | Singleton share, median | Online payload MiB, median | Offline payload MiB, median | Offline payload and frequency entries MiB, median |
|---|---:|---:|---:|---:|---:|---:|
| Previous scored | 18 | 4.256–4.414–4.747% | 91.735% | 2.045 | 0.092 | 0.206 |
| Fresh scored | 18 | 4.282–4.488–4.699% | 91.646% | 2.097 | 0.094 | 0.212 |
| Previous warm-ups | 6 | 4.430–4.585–4.674% | 91.621% | 1.999 | 0.093 | 0.204 |
| Fresh warm-ups | 6 | 4.427–4.505–4.595% | 91.592% | 2.079 | 0.094 | 0.211 |

For individual fresh scored inputs the difference between the online packed payload and the offline packed payload plus frequencies ranged from **1.743 to 2.002 MiB**. A transition from a 32 MiB process budget to 24 MiB requires a larger reduction across the whole process. The original solver's actual allocation and reuse behavior needs direct measurement to connect these figures to that budget. The analyzer matched the signed hashes of all 680,975 previous and 690,934 fresh rows. A second calculation using remaining counts reproduced all four maxima and their earliest attaining cuts on every one of the 48 signed streams. [Previous per-stream results](previous.tsv) · [Whole-process memory comparisons](../README.md)

Consider the one-exterior stream through its first productive relation. A partial row carries one exterior label, and every subsequent row with that label must be paired with the **first** row bearing it. For this question a first-row payload is an independent, opaque record. Incoming rows can be processed immediately and pair outputs are write-only. The model charges persistent records across cuts, assumes irrevocable input consumption, and excludes reconstructing a dropped payload by computation or by rereading stored output. Full rows have no exterior label. [Original stream and endpoint audit](../../equivalence/README.md)

## Exact retention with a known label schedule

Number all rows from one. Cut $t$ is just after processing row $t$, with cut zero before any row. For exterior label $e$, write $f_e$ and $l_e$ for the positions of its first and last occurrences. The minimum number of simultaneously retained first records is

$$
\max_{0\le t\le m} \sum_e \mathbf 1\{ f_e\le t < l_e \}.
$$

For the lower bound, fix a cut. Each counted label has an arbitrary first payload behind the cut and a required output involving that payload ahead of it. Any two histories differing in one such payload must be distinguishable by the state at the cut, because an identical continuation forces different output. Independent records make these requirements simultaneous. For attainment, retain the first row of a repeated label, output each later pair as it arrives, then release the first row immediately after the last pair. A singleton never enters the live set. The same sweep is exact for the total bytes in a specified indivisible payload format by weighting each indicator with the byte length of its first payload. The maximizing cuts for count and bytes can differ.

If the future is unknown and any continuation is possible, every distinct exterior label seen so far can occur on the very next row. An exact one-pass implementation must therefore preserve the information in **every** first payload seen so far. Retaining one per distinct label meets the bound. We measure this high-water mark before the end-of-stream notification. Extra working space for the current row or output, and any use the consumer makes of pairs already emitted, are separate. The indistinguishability proof concerns arbitrary payloads. A solver exploiting algebraic structure or inlining row recovery satisfies different assumptions.

## Formats, accounting and checks

- **Payload.** The chosen packed representation holds a 16-byte unsigned square argument, one sign byte, a 2-byte factor-list length and 4 bytes per original indexed exponent. An exterior key belongs to the dictionary. The trace's diagnostic coordinates are excluded. The output reports both exponent-list bytes alone and the full modeled payload. These are serialized byte lengths.
- **Frequency information.** One preliminary pass counts all labels before a new streaming pass. The second pass decrements counts and removes exhausted symbols. In a packed table, a 32-bit label and a 32-bit remaining count cost eight bytes per entry. At cut zero there are as many entries as distinct labels. At cut $t$ the ideal packed table contains one entry for each symbol occurring strictly after $t$. We report the peak of the *simultaneous* table and live payload total over cuts. Hash slots, alignment, payload lookup, allocator slack and the storage backing a replay are additional costs.
- **Replay.** With a provided schedule, the interval bound is attainable in a single payload pass. Obtaining the frequency table from the original stream costs a prior complete scan and requires the second pass to see the same events. On a live computation, even locating the terminal cut can require completing the first pass. The measurements use already archived data and provide no runtime estimate for replay.
- **Other solver memory.** The original collector retains row IDs for downstream combinations. Later square reconstruction may still need the partial rows after their last exterior match. The theorem bounds only persistence required by first-payload pairing. Translating it to whole-process RSS or a 16/24 MiB cap would require accounting for elimination, reconstruction, factor bases, sieve arrays and allocation policy.

Each fixture row records the signed multiplier, the SHA-256 of the full accepted stream, the audited row and exterior counts, the number of singleton labels and the first cut attaining each measured peak. Cuts count every input row including full relations. The analyzer checks the signed stream hash and counts against the independent endpoint ledger. It also directly scans the prefix and suffix at every cut on 1,093 short sequences over two exterior labels and one full-row symbol, with unequal payload lengths. It checks both maxima and the earliest cut attaining each maximum. [Analyzer](lifetimes.py)

```sh
python3 -B lifetimes.py --examples-only
python3 -B lifetimes.py --replay-check /path/to/previous-traces ../../equivalence/summary.tsv previous.tsv
python3 -B lifetimes.py --replay-check /path/to/holdout-traces ../endpoints.tsv holdout.tsv
python3 -B lifetimes.py --summarize holdout.tsv
```
