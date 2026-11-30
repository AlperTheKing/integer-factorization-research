# Equal-information factor-sum wheels at a 2²⁴ window

On the 66 ordinary products, the mean count was 564.5 entries plus probes with 7 and 11 on the baby side, 508.5 with both on the giant side, and 496.5 with 7 on the baby side and 11 on the giant side. All three variants use exactly the same information about the possible factor sum. All three missed the factors on every ordinary input. The earlier wheel using only 1440 took 970.2 visits. These results measure table entries and probes and give no wall-clock ratios. [Exact aggregate counts](split-model.tsv) · [Mathematical derivation and prior art](split_literature.md)

## Design

The fixed replication manifest contains 66 ordinary, 66 close and 66 larger-gap (“far”) synthetic semiprimes. Each class covers every integer width from 72 through 104 bits twice, once from each of seeds 104971 and 104981. The factors supplied with the manifest are used only to check the product and recover the correct stopping index for the model. Every arm pays for all baby entries and visits allowed signed giant indices in increasing order, including negative indices. The full count scans the entire interval. The stopped count ends at the first valid factor pair and equals the full count on a miss. All 132 constructed close and far inputs lie inside the window. [Certified input manifest](../results/hyper104-ext-inputs.tsv) · [Earlier timing and panel description](bsgs.md)

Each arm has baby wheel $1440e$ and giant wheel $Q$. The four bottom allocations in the table use the same joint wheel $1440\cdot77=110880$. Two label-free rules select the stride. The **balanced** rule minimizes the leading cost over permitted strides, as in the Rust implementation. The **exact** rule minimizes full baby entries plus giant probes, breaking ties toward smaller strides. It enumerates every stride that could beat the incumbent because the baby count grows with stride. The choice of stride uses only $N$, $L$ and the wheels. CRT generation allows the model to give the one-sided combined wheel all its information without charging setup. [Model](split_model.py) · [Rust stride and giant ordering](split.rs)

| Baby wheel | Giant wheel | Close, full / stopped | Far, full / stopped | Ordinary, full = stopped |
|---|---:|---:|---:|---:|
| 1440 | 1 | 974.9 / 486.9 | 1,013.5 / 704.7 | 970.2 |
| 1440·7 | 1 | 690.9 / 343.5 | 710.8 / 493.3 | 692.6 |
| 1440 | 7 | 693.1 / 347.1 | 712.8 / 493.6 | 694.8 |
| 1440·11 | 1 | 693.0 / 348.9 | 717.0 / 490.1 | 690.0 |
| 1440 | 11 | 694.3 / 347.7 | 717.2 / 496.7 | 691.4 |
| 1440·77 | 1 | 561.6 / 410.6 | 580.7 / 486.6 | 564.5 |
| 1440·7 | 11 | 494.9 / 251.2 | 505.9 / 353.7 | 496.5 |
| 1440·11 | 7 | 495.6 / 262.2 | 509.5 / 365.9 | 496.9 |
| 1440 | 77 | 507.0 / 254.3 | 517.5 / 357.8 | 508.5 |

Entries are mean visits across the 66 inputs of each class under the exact full-count stride rule. For the Rust balanced rule, 1440 with giant wheel 77 gives 254.5, 358.2 and 508.6 stopped visits on close, far and ordinary respectively. With giant wheel 1, the balanced model reproduces every archived C stride, baby count and stopped giant count on the 198 inputs. [Exact sums for both policies](split-model.tsv) · [C counters, method 6](../results/hyper104-bsgs-ext.tsv)

## Quantifying stride and carry costs

On every input the optimal one-sided stride with the combined wheel was its minimum permitted value of 110880, requiring 152 full-window probes. For the same combined sieve density $\rho$, both layouts have the same continuous count optimum $2\sqrt{L\rho}$. Relative to that number, the combined one-sided layout spent an extra 73.9, 81.8 and 75.7 visits on average for close, far and ordinary respectively. Moving 77 to the giant side left an excess of 19.3, 18.6 and 19.6 visits. Those full scans included 19.0, 18.7 and 19.4 probes at negative giant indices. The excess combines stride rounding, wheel phases and the finite envelope. The negative indices can include the actual hit.

For the full-window count, one-sided divided by split ranged from 0.942 to 1.364 on individual inputs. The 77-on-giant variant won 157 of 198 inputs, tied once and lost 40. One input-only rule can choose the lowest modeled full count among the four equal-information arrangements, charging zero for computing the plans themselves. It gives 492.9, 504.5 and 494.2 full visits in the three classes. Its stopped counts are 257.7, 356.8 and 494.2. The lowest full count need not minimize the count through the first hit. The model excludes wheel setup, unequal costs of the two operations, modular arithmetic, alias checks, memory, and fallback.

## Reproduction

From this directory run

~~~sh
python3 -B split_model.py > /tmp/hyper104-split-model.tsv
diff split-model.tsv /tmp/hyper104-split-model.tsv
python3 -B split_model.py --cases > /tmp/hyper104-split-model-cases.tsv
~~~

The individual output gives the stride, hits, baby entries, full probes, negative probes and stopped probes. The aggregate stores integer sums to preserve every reported mean. The selected rows break ties in the order of the four equal-information allocations in the table.
