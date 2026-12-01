# Resident memory, initialization and batch throughput

On this M5 Max the training-selected join11 used 5.95–5.97 MiB of additional peak resident memory over the A4-warmed process. Stock TIFA used 1.66 MiB. With two resident workers the join completed a batch of 24 distinct inputs in 27.197 ms against 30.470 ms for TIFA. [Fixed protocol](protocol.md) · [Native context and source identities](../native/README.md)

| Complete service | Resident growth, MiB | Whole process peak, MiB | Load and explicit initialization, ms | First complete warm-up call, ms |
|---|---:|---:|---:|---:|
| join11 | 5.953–5.969 | 38.469–38.594 | 1.408–1.451 | 4.998–5.016 |
| Stock TIFA | 1.656–1.656 | 34.156–34.344 | 0.391–0.398 | 5.494–5.536 |
| Stock VO default | 7.688–7.766 | 40.016–40.250 | 3.658–3.752 | 3.126–3.167 |
| Serial msiqs | 0.719–0.828 | 33.422–33.484 | 0.267–0.268 | 3.721–3.755 |

Each interval spans two fresh processes. Every process imports the same Python/ctypes harness, reads the manifest and warms A4 on the two prime labels of index zero. The initialization clock then covers loading one native adapter and creating its explicit context. The first-call clock covers full factorization of a separate balanced warm-up input, reconstruction, A4 and checking both labels. TIFA also builds its permanent curve plans on first use. The join retains a VO208 context and the TIFA plans. Stock VO's complete wrapper retains both VO contexts. These initialization choices affect resident memory. The following 120 holdout calls run once per child for a total of 960 validated holdout outputs. [Raw RSS and timing observations](peak.tsv) · [Common complete-output verification](../bench/timing.py)

Whole-process peaks come from Darwin wait4. Resident growth is the process's own panel high-water mark minus the value just before native library loading. It includes library and allocator pages as well as solver buffers. Pages reused below an earlier high-water mark may go undetected. The main latency measurements used the native configurations at their measured working sizes. No fixed memory ceiling was imposed. [Collector](collect.py)

| Complete service | One worker, ms per batch | Two workers, ms per batch | Ratio |
|---|---:|---:|---:|
| join11 | 47.711 | 27.197 | 1.75× |
| Stock TIFA | 53.072 | 30.470 | 1.74× |
| Stock VO default | 66.068 | 34.554 | 1.91× |
| Serial msiqs | 82.701 | 43.744 | 1.89× |

Each cell is the median of four complete, interleaved batch runs. Every run processes the same 24 fresh semiprimes, four from each width class. In the two-worker condition, each process receives two per width. The parent wall clock spans release of the already-warm workers through receipt of all 24 completion IDs. Each child verifies the complete factors, exact reconstruction and A4. All 768 timed calls passed. The workers process different integers concurrently. The single-input latency comparison uses one worker per integer. [Raw batch wall times](batch.tsv)

Run from this directory using the frozen primary in the parent selection receipt. The collector verifies the binaries and input manifest against the main timing study before starting fresh workers.

```sh
python3 -B collect.py --primary join11 --experiment memory --stock "$STOCK" --native "$NATIVE" --a4 "$A4"
python3 -B collect.py --primary join11 --experiment batch --stock "$STOCK" --native "$NATIVE" --a4 "$A4"
```
