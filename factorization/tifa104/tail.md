# Adaptive final candidate batches in serial TIFA SIQS

The isolated policy reduced the development mean of per-input median times from 247.749 to 240.023 µs using TIFA's default setting. The speed ratio was 1.03219×, with a width-stratified 95% bootstrap interval of 1.02529–1.03921 and 99/132 input wins. At 96–104 bits it was 1.03055×. The counter build processed 119,181 candidates in 690 groups, used 120 shortened groups and encountered zero empty shortened groups. The sum of local requested-quota reductions was 11,086. All 2,112 timed factor pairs were correct with zero FLINT fallbacks. [Per-input measurements](tail-dev-cases.tsv) · [Fresh-process walls](tail-dev-runs.tsv)

The first candidate batch and every batch with more than 32 relations still needed use TIFA's original size. For a smaller positive deficit $r$, let $c$ be the number of candidates in the previous batch and $g$ the number of new relations retained after smoothness testing and duplicate removal. With $g>0$, request $\min(B,\max(16,\lceil5rc/(4g)\rceil))$ candidates. Here $B$ is the stock next-batch size, already limited by the original array capacity. The factor $5/4$ allows for changes in yield. This single preset was fixed before the development measurement.

The native scanner saves the next unprocessed position when a batch fills, and its sieve filler resumes that chunk. No candidate is discarded by shortening a group. Zero gain restores the stock batch size on the next iteration. An empty shortened batch does not consume a full-batch stall allowance. Subsequent empty stock batches follow the existing stall handling. All standard wall-limit, retry, fallback and post-factor checks stay active. The change applies within the serial collector and uses observed counts computed from the current input. Threaded SIQS keeps the stock policy. [Rust rule and tests](tail.rs) · [Pinned source adapter](tail_build.py)

Build from the experiment directory using the pinned stock source and the library prefixes from the existing scalar control. The build creates independent timing and diagnostic executables. The latter records the candidate slots processed, shortened batches, zero-gain recoveries and the sum of the local reductions in requested quota. This last counter does not account for additional subsequent batches. [Stock build](../hasse104/tifa.md)

~~~sh
python3 -B tifa104/tail_build.py "$TIFA_BUILD" "$TAIL_BUILD" "$GMP" "$FLINT" "$MPFR"
"$TAIL_BUILD/tifa-service-counts" < reference104/replication-inputs.tsv
python3 -B tifa104/bench.py time "$TIFA_BUILD/tifa-service" "$TAIL_BUILD/tifa-service" \
    reference104/replication-inputs.tsv "$OUT/tail-dev"
python3 -B tifa104/bench.py summarize "$OUT/tail-dev-cases.tsv"
~~~
