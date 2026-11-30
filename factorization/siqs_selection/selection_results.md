# Fitted provider choice at a reached SIQS leaf

**Speed rule for prospective validation: use crossover at every SIQS leaf** (parameter 513). With the registered minimum sample counts, it had the lowest reconstructed mean whole-request time on O/P, 28.723 ms. The closest eligible mixed rule selected the embedded provider below 144 bits and took 28.750 ms. Of 64 requests, 38 reached no SIQS leaf and 26 reached exactly one, between 105 and 200 bits. Each input followed the same leaf-entry sequence in the two forced-provider traces. [Frozen rules and scoring](selection_protocol.md) · [Durable parameter and hashes](selection_fit.json) · [All thresholds](selection_grid.tsv)

| Reconstructed O/P policy | Leaf calls sent to embedded / crossover | Mean complete request | Requests within 16 MiB on all four runs | Largest recorded worker RSS |
|---|---:|---:|---:|---:|
| Always crossover | 0 / 26 | 28.723 ms | 57/64 | 39.30 MiB |
| Always embedded | 26 / 0 | 29.581 ms | 64/64 | 15.25 MiB |
| Embedded from 176 bits | 7 / 19 | 29.051 ms | 64/64 | 15.61 MiB |
| Faster measured endpoint per input, after timing | 3 / 23 | 27.801 ms | 59/64 | 23.36 MiB |

The hindsight choice bounds the benefit of switching between these two recorded complete paths at **1.033×** over always using crossover on these inputs. In the O-only fit, the fastest supported split sent operands from 184 bits to embedded. On P it took 27.603 ms against 27.435 ms for crossover, and only two P inputs reached that threshold. Training on P selected crossover everywhere. All projections use the crossover time and RSS for each of the 38 shared no-leaf cases, so timing variation between endpoints on those cases contributes no fitted improvement. [Panel transfer](selection_transfer.tsv) · [Scores and observed peaks](selection_scores.tsv)

**Resource-sensitive rule for prospective validation: send operands of 176–512 bits to embedded and use crossover otherwise** (parameter 176). This was the quickest eligible rule whose projected per-input peaks all stayed within 16 MiB. Compared with the speed rule it added 1.14% to the reconstructed mean time. Both timing and RSS combine measurements of separate force-provider executables. A single integrated process can have different memory residency and timing. The observed maximum characterizes these training examples. [Input-by-input route evidence](router_op.tsv) · [Training and verification program](selection.py)
