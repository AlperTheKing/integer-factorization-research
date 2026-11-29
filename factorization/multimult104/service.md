# Complete MPQS with one matrix across several multipliers

A shared matrix saved rank-1 polynomials on **72 of 132** fresh balanced 72–104-bit semiprimes when ranks 2, 3 and 4 each supplied a prefix of 16 polynomials. The other 60 cases tied the matched separate-matrix control. The pooled service used 7,364 rank-1 polynomials plus 6,320 side polynomials and averaged **500.322 µs** for complete factorization. Keeping the three side prefixes separate averaged **490.976 µs**. Online rank 1 on its own averaged **272.143 µs**, and direct classical MPQS averaged **289.336 µs**. All 19,008 timed invocations returned both independently proven prime factors, with zero full-factorization fallbacks. [Fixed protocol](service_protocol.md) · [Complete measurements](service_times.tsv) · [Summary with paired intervals](service_summary.tsv)

| Multipliers and prefix per secondary | Separate, µs | Shared, µs | Rank-1 polynomials, separate / shared | Side polynomials, either | Cases sharing saved rank-1 polynomials | Separate / shared time, paired 95% interval |
|---|---:|---:|---:|---:|---:|---:|
| Rank 2 before rank 1, 4 | 294.167 | 295.327 | 8,201 / 8,197 | 528 | 3 | 0.9961 [0.9913–1.0008] |
| Rank 2 before rank 1, 16 | 336.991 | 345.288 | 8,123 / 7,992 | 2,112 | 34 | 0.9760 [0.9701–0.9822] |
| Ranks 2–4 before rank 1, 4 | 363.160 | 368.233 | 8,201 / 8,177 | 1,584 | 14 | 0.9862 [0.9811–0.9914] |
| Ranks 2–4 before rank 1, 16 | 490.976 | 500.322 | 8,034 / 7,364 | 6,320 | 72 | 0.9813 [0.9721–0.9921] |

The longest prefix yielded 23 productive factorizations during shared replay, versus 6 during separate replay. Two more inputs split directly inside a secondary native solver in both modes. For all four schedules, the side polynomial counts and buffered relation counts match exactly within every separate/shared pair. The best shared policy averaged 295.327 µs. Other controls were stock MPQS at 312.924 µs and the same ranked binary with collection disabled at 267.558 µs. These timings include selection, factor-base setup for every attempted rank, sieve, buffering, elimination, extraction, FLINT primality checks and any fallback. The difference between the direct and disabled controls includes compiled layout and ranking implementation effects. [Per-input work and exact checks](service_audit.tsv) · [Complete service](service.c)

## Why cross-multiplier cancellation is valid

A native row carries the exact identity (Ax+B)² − kN = (−1)ˢ r ∏pᵉ. For each multiplier k the left square is congruent to the signed factorization on the right modulo the same N. All families therefore share one sign column and one column per numerical prime. The collector equates a native residual with a union prime whenever their integer values coincide. Other residuals retain their entire integer value as a label. Two identical labels make a square, even when that value is composite. Leaving a composite label intact can omit dependencies available after its own factorization. The admissible row stream consists of the native accepted relations. The separate and pooled controls use the same representation and source rows.

The service keeps one native kernel context per width and switches its multiplier between runs. The ranked kernels choose the original eligibility mask, classical score through 97 and the original candidate order at score ties. Secondary native matrices remain live and may factor N immediately. Secondary accepted rows are buffered until rank 1 provides the final factor base. Replay remaps local factors into a shared numerical union and then consumes rank-1 rows online. The separate control clears its parity matrix and residual table between every family while retaining the identical map. Input-dependent buffers are released before returning and every rank-1 retry rebuilds its collector. A union larger than the 1,088-column implementation capacity drops the added collector and continues with the ordinary native solver. The audit aborts on an oversized union. All 1,584 audit runs completed. The independent ranking implementation reproduced the service's selected multipliers across the panel. [Ranking provider](trace_build.py) · [Private kernel integration](service_build.py) · [Shared single-family elimination kernel](../cfrac104/fused.c)

In the counted build each emitted row is checked by reconstructing both sides of the signed identity with GMP integers before insertion into the matrix. Across the twelve methods the audit checked 723,582 native row emissions, including repeated source rows on matching policies. The native collector also verifies that each recovered dependency gives congruent squares, then tests both gcds. The 104,200 rows consumed by the longest pooled policy include 48,930 side rows; 1,548 row submissions promoted a residual to a union-prime column. The timed binary omits the per-row GMP audit and diagnostic counters. Congruent-square and final-factor checks remain active in every build. All twelve methods occupy each order position once per input and each ordered pair of distinct methods occurs once as immediate within-block predecessor. A preliminary process overlapped an unrelated CRT check for several seconds. The entire timing panel was rerun exclusively; the archived timing file contains the latter run. Intervals resample public inputs and compare summed per-input medians within this one arm64 host. [Public sample and labels](service_inputs.tsv) · [Timing and order verification](service_report.py)

## Memory

Each method received three fresh processes loading only its two native contexts. All 4,752 memory-run factorizations returned correct factors. Median process high-water RSS was 4,080 KiB for direct classical MPQS, 4,048 KiB for the disabled ranked copy, 4,928 KiB for online rank 1, 5,104 KiB for the shortest shared policy and 5,600 KiB for the longest shared policy. For the longest matched separate policy it was 5,616 KiB. Three-run RSS ranges for the longest pair were 5,456–5,600 KiB shared and 5,504–5,616 KiB separate. Allocator high-water variation is large relative to their median difference. The separate and shared variants both reserve the same 137,696-byte static planner in this executable, primarily a 65,536-entry prime-index table. Across all inputs, the longest shared policy's requested collector-plus-prefix-buffer peak was at most 518,362 bytes, including a conservative allowance for reallocating the saved rows. The corresponding separate peak was 502,797 bytes and online rank 1 used at most 288,706 bytes without a prefix buffer. Native context storage is shared across ranks; all native and library pages are included in process RSS. [Per-process measurements](service_memory.tsv) · [Requested bytes and result by input](service_audit.tsv)

## Reproduction

From the repository root, use the same pinned YAFU checkout, scalar references and library prefixes as the classical-scoring study. The report accepts the direct audit output, including optional clocks; unneeded audit clock and order columns were removed when storing service_audit.tsv in this directory.

```sh
out=/tmp/asal-multimult-service
mkdir -p "$out"
python3 -B factorization/multimult104/service_inputs.py "$PARI_LIBRARY" > "$out/inputs.tsv"
python3 -B factorization/lp104/multiplier_build.py "$YAFU_SRC" "$out/refs" "$GMP_PREFIX" "$FLINT_PREFIX" "$MPFR_PREFIX"
python3 -B factorization/multimult104/service_build.py "$YAFU_SRC" "$out/live" "$out/refs" "$GMP_PREFIX" "$FLINT_PREFIX" "$MPFR_PREFIX"
python3 -B factorization/multimult104/service_build.py "$YAFU_SRC" "$out/audit" "$out/refs" "$GMP_PREFIX" "$FLINT_PREFIX" "$MPFR_PREFIX" --audit
"$out/audit/bench" --audit < "$out/inputs.tsv" > "$out/work.tsv"
"$out/live/bench" < "$out/inputs.tsv" > "$out/timing.tsv"
python3 -B factorization/multimult104/service_report.py "$out/inputs.tsv" "$out/work.tsv" "$out/timing.tsv" > "$out/summary.tsv"
for repeat in 0 1 2; do
    for index in 0 1 2 3 4 5 6 7 8 9 10 11; do
        "$out/live/bench" --memory "$(( (repeat + index) % 12 ))" < "$out/inputs.tsv"
    done
done
```
