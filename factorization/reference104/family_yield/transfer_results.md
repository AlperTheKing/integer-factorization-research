# Independent scalar root-table confirmation

The frozen selection rule chose q9_rust on 18 earlier products, saving 9.292% over stock msiqs in the one-worker training comparison. The confirmation evaluated 12 new balanced products across 198, 202 and 206 bits. [Frozen gate](transfer_gate.json) · [Independent inputs](transfer_inputs.tsv)

| Total workers | Reference | Reference / candidate | Paired 95% interval | Candidate wins | Wall time saved |
|---:|---|---:|---:|---:|---:|
| 1 | q9 | 1.0735 | 1.0705–1.0764 | 12/12 | 6.85% |
| 1 | stock | 1.1026 | 1.0997–1.1056 | 12/12 | 9.31% |
| 2 | q9 | 1.0737 | 1.0678–1.0793 | 12/12 | 6.86% |
| 2 | stock | 1.1153 | 1.1094–1.1213 | 12/12 | 10.34% |

216 formal calls and 54 warm-ups had both endpoint checks and exact products verified against the raw receipts. There were 0 recorded failures. Ratios above one favor the selected Rust implementation. The intervals are stratified paired input bootstrap estimates. [Coverage](transfer_coverage.tsv) · [Times and process peak RSS](transfer_summary.tsv) · [All paired contrasts by width](transfer_ratios.tsv) · [Raw receipts](transfer_receipts.jsonl.gz)

The primary fresh one-worker saving of 9.31% met the 2% target, and its paired interval excludes one. This assessment applies to the measured portable build and generated balanced products.
