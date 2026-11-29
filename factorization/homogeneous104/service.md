# Complete MPQS using primitive rational slopes

The shortest homogeneous extension took **248.883 µs** per complete factorization on 132 fresh balanced 72–104-bit semiprimes. The existing online collector using only the ordinary v = 1 native sieve finished in **241.852 µs**. The extension through denominator 16 on four native polynomials reduced the number of ordinary native polynomials from 7,827 to 7,252 but took **373.653 µs**. All 19,008 timed calls returned both independently proven prime factors through their native paths. [Frozen protocol](service_protocol.md) · [All timings](service_times.tsv) · [Summary and paired intervals](service_summary.tsv)

| Extra denominators, number of native polynomials | Original integer extension, µs | Rational slopes, µs | Integer / slope time, pointwise paired 95% interval | Native polynomials, integer / slope | Extra rows, integer / slope |
|---|---:|---:|---:|---:|---:|
| 2–4, first 1 | 250.606 | 248.883 | 1.0069 [0.9994–1.0151] | 7,754 / 7,770 | 1,446 / 1,059 |
| 2–4, first 4 | 281.443 | 276.218 | 1.0189 [1.0104–1.0278] | 7,512 / 7,608 | 6,006 / 4,172 |
| 2–16, first 1 | 272.720 | 270.333 | 1.0088 [1.0000–1.0188] | 7,678 / 7,690 | 2,548 / 2,616 |
| 2–16, first 4 | 385.385 | 373.653 | 1.0314 [1.0241–1.0380] | 7,245 / 7,252 | 10,386 / 10,361 |

The matching integer service extends the v = 1 interval to previously unexamined positions, using the same nominal side length as the slope service and the same scalar source for scoring and exact factorization. For the longest schedule, the two methods examined 4,354,472 nominal side positions. The rational implementation painted only 3,111,149 of them, since every primitive numerator at even denominator is odd. There were 2,543,235 primitive coordinates and 10,591 score-qualified candidates. The integer extension painted all 4,354,472 positions and inspected 10,477 candidates. The two methods generated almost equal numbers of useful side rows. The shorter running time over the matched integer extension on both seeds (1.0266× and 1.0359×) reflects the complete implementation, including this coordinate compression. None of the scheduled side prefixes completed a factorization before native v = 1 sieving resumed. [Per-input positions and useful rows](service_audit.tsv) · [Paired comparison by public seed](service_summary.tsv)

Other complete controls averaged 282.833 µs for original stock MPQS, 269.488 µs for the independent classical-score kernel and 248.862 µs for the classical-score kernel in the changed layout with the collector disabled. The scheduling and compilation differences across controls matter at these margins. The shortest homogeneous service and the disabled path were within 0.021 µs of each other; the online v = 1 service led both. The benchmark charges all per-input work, including the integer square root, basis setup, reciprocal tables, coordinate transforms, allocated storage, side sieving, native continuation, matrix operations and output verification. [Complete driver](service_bench.c) · [Checked outputs](service_times.tsv)

## Relations, scores and exact checks

For a native polynomial with C = (B²−kN)/A, the service uses Q(u,v) = A u² + 2Buv + C v². The identity (Au+Bv)² − kNv² = A Q(u,v) supplies a signed native-base relation modulo N for every accepted coordinate. The collector restores all active factors of A, retains every factor-base exponent with multiplicity and joins identical opaque integer residuals below 2²⁰ across native and side rows. Every method keeps the original native solver and uses the same full FLINT fallback if native factoring fails. [Relation and collector integration](service.c) · [Native kernel instrumentation](service_build.py)

For a denominator v ≥ 2 and native interval length L, each side band has width max(1, floor(L/(2v))) and is centered at floor(v(±floor(sqrt(kN))−B)/A). Overlapping bands are united. Only gcd(u,v) = 1 is eligible. At an ordinary prime p not dividing v, a native root t becomes the side progression u ≡ vt modulo p. For even v, the compressed index j represents u = u₀ + 2j from an odd u₀; the progression start is (vt−u₀)/2 modulo the odd prime. For odd primes dividing v, primitive positions can contribute one score weight only if p also divides A. Dyadic credit uses the norm modulo 32. The fixed approximate threshold uses its original 32-position interval even when physical storage is compressed. The score intentionally admits only a subset of mathematically smooth or single-cofactor rows. [Shared geometry](geometry.h) · [Fixed score rule](service_protocol.md)

An independent audit build recomputed each signed identity with GMP and verified the first landed coordinate of every transformed odd-prime progression directly modulo p. Across all methods it checked 583,314 emitted row instances, including 38,594 side rows. An independently compiled dense-coordinate control evaluates the same thresholds without the odd-numerator compression. Its ordered byte stream matched the compressed build on all 1,584 method/input pairs. The 52,739,219-byte stream includes all 583,314 rows, with root, sign, denominator, integer residual and ordered factors, plus 1,188 input/attempt headers. Its SHA-256 is 67d7acfa0464542866236b00ed45ea66244243727424eec7d9fe1d77a4b90b74. Native prime-pair verification remains active in the timed build. [Public inputs](service_inputs.tsv) · [Checked counts](service_audit.tsv)

## Memory

Each of three fresh processes per policy allocated only its own two native contexts and processed all 132 inputs. Median process high-water RSS was 4,048 KiB for direct classical MPQS and for the same-layout disabled control, 4,720 KiB for the online v = 1 collector, 4,896 KiB for the shortest rational schedule, and 4,864 KiB for the longest rational schedule. The longest matched integer extension used 4,768 KiB. The longest slope and integer ranges were 4,800–4,880 and 4,768–4,784 KiB respectively. All 4,752 memory-run outputs were verified. The common executable reserves 34,896 static bytes for the side plan. Requested per-input collector-plus-score-buffer peaks were 288,706 bytes for online v = 1, 290,754 for each slope policy, and 291,778 for its integer counterparts. These figures include temporary collector reallocations; RSS also reflects allocator behavior, libraries and native working pages. [Fresh-process observations](service_memory.tsv) · [Per-input algorithm storage](service_audit.tsv)

## Reproduction

From the repository root, with the pinned YAFU checkout and the same scalar dependencies as the classical multiplier study, the following commands rebuild the public timed panel, the exact proof ledger and the dense comparison. Audit clock and order columns can be retained when generating a summary. The published audit file omits those fields.

```sh
out=/tmp/asal-homogeneous-service
mkdir -p "$out"
python3 -B factorization/homogeneous104/service_inputs.py "$PARI_LIBRARY" > "$out/inputs.tsv"
python3 -B factorization/lp104/multiplier_build.py "$YAFU_SRC" "$out/refs" "$GMP_PREFIX" "$FLINT_PREFIX" "$MPFR_PREFIX"
python3 -B factorization/homogeneous104/service_build.py "$YAFU_SRC" "$out/live" "$out/refs" "$GMP_PREFIX" "$FLINT_PREFIX" "$MPFR_PREFIX"
python3 -B factorization/homogeneous104/service_build.py "$YAFU_SRC" "$out/audit" "$out/refs" "$GMP_PREFIX" "$FLINT_PREFIX" "$MPFR_PREFIX" --audit
python3 -B factorization/homogeneous104/service_build.py "$YAFU_SRC" "$out/dense" "$out/refs" "$GMP_PREFIX" "$FLINT_PREFIX" "$MPFR_PREFIX" --audit --dense
ASAL_HM_AUDIT_STREAM=1 "$out/audit/bench" --audit < "$out/inputs.tsv" > "$out/work.tsv" 2> "$out/compact.rows"
ASAL_HM_AUDIT_STREAM=1 "$out/dense/bench" --audit < "$out/inputs.tsv" > "$out/dense-work.tsv" 2> "$out/dense.rows"
cmp "$out/compact.rows" "$out/dense.rows"
"$out/live/bench" < "$out/inputs.tsv" > "$out/timing.tsv"
python3 -B factorization/homogeneous104/service_report.py "$out/inputs.tsv" "$out/work.tsv" "$out/timing.tsv" > "$out/summary.tsv"
for repeat in 0 1 2; do
    for index in 0 1 2 3 4 5 6 7 8 9 10 11; do
        "$out/live/bench" --memory "$(( (repeat + index) % 12 ))" < "$out/inputs.tsv"
    done
done
```
