# How much could free selection between VO208 and msiqs save?

Across the 36 fresh inputs, a perfect per-input choice would take 116.654 ms on average, against 121.031 ms for msiqs, the faster single choice. That is a **1.0375× speedup** (3.62% less time). If the choice can depend only on bit length, even the best choice per width on this same sample gives **1.0039×**.

| Panel | Inputs | VO208 wins | msiqs wins | VO208 ms | msiqs ms | Perfect input choice ms | Speedup over best fixed choice |
|---|---:|---:|---:|---:|---:|---:|---:|
| First fresh | 18 | 17 | 1 | 121.034 | 125.946 | 118.949 | 1.0175× |
| Second fresh | 18 | 10 | 8 | 123.560 | 116.116 | 114.359 | 1.0154× |
| Both fresh | 36 | 27 | 9 | 122.297 | 121.031 | 116.654 | 1.0375× |
| Historical, all 200 bits | 10 | 6 | 4 | 359.081 | 321.977 | 312.770 | 1.0294× |
| Both fresh and historical | 46 | 33 | 13 | 173.772 | 164.715 | 159.288 | 1.0341× |

Each fresh panel has six inputs at each of 130, 160 and 200 bits. All twelve fresh 130-bit inputs favored VO208. At 160 bits VO208 won nine of twelve, and at 200 bits each implementation won six. The mean times weight inputs equally, so a large absolute difference on a 200-bit input can outweigh several small differences at 130 bits. Pooling in the historical panel weights 200-bit inputs more heavily.

The calculation uses each implementation’s median of four warm, complete calls on each input, including both A4 checks. For the input oracle, take the smaller median per input, then average. For the width oracle, take the smaller sum in each bit-width group, then combine. The speedup numerator is the smaller of the two fixed-arm means on the same row. Both oracles have hindsight and zero selection cost, and timing noise can change which median wins. These ceilings describe routing between these two measured implementations on these inputs. Other methods, modified solvers, parallel races and future inputs fall outside the comparison.

Run `python3 routing.py` in this directory to reproduce [the full table](routing.tsv) from [the saved calls](calls.tsv.gz). The script uses the input identifier, width, implementation, panel, repetition and complete time. It never reads the factor labels for selection.
