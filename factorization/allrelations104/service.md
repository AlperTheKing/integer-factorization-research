# Online MPQS with a selected large prime

Allowing a second large prime reduced the polynomial count on ordinary balanced 72–104-bit semiprimes. On two fresh cohorts, the four-anchor method used 7,810 polynomials and averaged 261.126 µs per factorization. The same executable with the added collector disabled averaged 254.875 µs. Sixteen anchors increased the number of admitted double-large-prime relations and raised complete time to 276.042 µs. All 8,448 timed calls returned both independently certified factors through their native path. [Frozen protocol](service_protocol.md) · [Measurements](service_times.tsv) · [Verified summary](service_summary.tsv)

| Complete scalar method | Mean µs | Polynomials | Extra single rows | Extra double rows | Square loops |
|---|---:|---:|---:|---:|---:|
| Original stock MPQS | 289.540 | — | — | — | — |
| Direct classical-score MPQS | 269.053 | — | — | — | — |
| Modified executable, extension disabled | **254.875** | 8,644 | — | — | — |
| Online collector, native rows alone | 263.141 | 7,960 | — | — | — |
| Four anchors, one large prime | 262.798 | 7,922 | 249 | — | — |
| Four anchors, up to two large primes | 261.126 | 7,810 | 247 | 1,869 | 2 |
| Sixteen anchors, one large prime | 280.612 | 7,786 | 928 | — | — |
| Sixteen anchors, up to two large primes | 276.042 | **7,365** | 866 | 6,798 | 10 |

The matched single-prime to double-prime elapsed-time ratio was 1.0064 for four anchors (pointwise paired 95% bootstrap interval 0.9967–1.0169) and 1.0166 for sixteen anchors (1.0045–1.0281). The two seed-specific sixteen-anchor ratios were 1.0112 and 1.0220. The four-anchor double-prime method reached a 1.0304 ratio against the separately built direct classical kernel. The disabled copy of that same classical algorithm already reached 1.0556 against this reference. Its ratio to the four-anchor double-prime method was 0.9761. These observations limit attribution of small time differences to changes in the mathematics. The eight rotated repetitions balance method positions within an input. The immediately preceding method is correlated with method order, so small differences are specific to this benchmark. [Per-seed results and thread CPU measurements](service_summary.tsv)

## Candidate selection and exact relation recovery

Lenstra and Manasse describe double-large-prime partials and their graph cycles in MPQS. Their reported speedups at larger input sizes are not measurements for the range studied here. The prior three-bit widening of our native implementation saw no genuine two-prime residual on its 33-case traced subset. Here the low-score scan is conditioned on divisibility by a known extra prime. That makes its cofactor cheap to classify and yields genuine double-prime rows, including repeated-prime squares. [Lenstra and Manasse, *Factoring with Two Large Primes*](https://infoscience.epfl.ch/server/api/core/bitstreams/490ebcc2-36fb-4a5a-80fa-6a8e6f0831fe/content) · [Earlier widened-threshold experiment](../lp104/graph.md)

Choose the first 4 or 16 primes ℓ above the entire native basis for which kN has a nonzero square root. For each polynomial, scan the two progressions satisfying (Ax+B)² ≡ kN modulo ℓ. Only positions below the native high bit and above the ℓ-adjusted threshold enter the exact residual check. After removing ℓ, remove the native factor base with full multiplicity. Both matched policies accept a residual of one, corresponding to a single original external factor ℓ. The double policy also accepts one remaining prime q below 2²⁰ and maps q = ℓ to a square. When both factors are promoted, only the smaller can emit the row. All original native rows remain eligible, with a native cofactor equal to a promoted prime routed into its parity column. The original native solver remains available while the online collector runs. FLINT fallback, final primality checks and complete factor output are inside the benchmark entry point. [Scalar implementation](service.c) · [Native kernel integration](service_build.py) · [Complete driver](service_bench.c)

Algebraically, an anchored ℓq row is a one-large-prime partial over a factor base enlarged by the chosen ℓ values. Two promoted primes give an ordinary smooth row over that enlarged base. The experiment implements selective visits to two progressions per prime and a degree bound relative to the original base. It gives no general bound on the speed of a full enlarged-factor-base sieve or on a general double-large-prime collector.

## Per-method memory

The four-anchor double-prime service had median peak process RSS of **4,800 KiB**, compared with **4,032 KiB** for the same native executable with the collector disabled and **4,736 KiB** for the matched four-anchor single-prime service. Sixteen anchors raised peak RSS to **4,976 KiB** and the collector required a larger partial-relation table on at least one input. These are separate runs from the elapsed-time measurements. Each of 40 fresh processes created exactly the selected method's two native contexts, then returned both correct factors on all 132 public inputs. [Raw memory observations](service_memory.tsv) · [Standalone memory driver](service_memory.c)

| Method | Startup peak RSS, KiB | After both contexts, KiB | Full-panel peak RSS, median [min–max] KiB | Peak collector bytes including resize | Partial row / hash slots at peak |
|---|---:|---:|---:|---:|---:|
| Stock | 2,272 | 2,768 | 4,032 [4,032–4,032] | 0 | 0 / 0 |
| Classical | 2,272 | 2,752 | 4,064 [4,064–4,064] | 0 | 0 / 0 |
| Disabled | 2,272 | 2,736 | 4,032 [4,032–4,032] | 0 | 0 / 0 |
| Online only | 2,272 | 2,736 | 4,640 [4,640–4,704] | 165,826 | 1,024 / 2,048 |
| Four anchors, single | 2,272 | 2,736 | 4,736 [4,720–4,784] | 166,534 | 1,024 / 2,048 |
| Four anchors, double | 2,272 | 2,736 | 4,800 [4,736–4,800] | 166,534 | 1,024 / 2,048 |
| Sixteen anchors, single | 2,272 | 2,736 | 4,928 [4,864–4,928] | 187,138 | 1,024 / 2,048 |
| Sixteen anchors, double | 2,272 | 2,736 | 4,976 [4,960–5,072] | 322,306 | 2,048 / 4,096 |

The two native context structs occupy 120,760 and 537,448 bytes on this ABI. Their allocated blocks, including the structs, sieve and relation arrays, matrix and GMP limbs, occupied 418,176 and 2,015,744 allocator bytes immediately after construction. Maximum combined native allocations sampled after each complete input were 2,434,480 bytes for stock, classical and disabled, and 2,434,096 bytes for the five online paths. The fixed planner occupies 22,048 bytes of static storage in this common executable. The three direct paths never initialize it. The zero-anchor collector uses its native base portion, and the anchored modes also populate divisor inverses, limits and anchor records. The static reservation exists from process startup. [Allocation inspection from the pinned native destructors](service_build.py) · [Planner layout](service.c)

Collector bytes count requested table sizes and the fixed collector state including temporarily overlapping allocations while tables grow. For sixteen-anchor double, the peak comprised 51,970 fixed bytes, 180,224 bytes for the new partial-row and hash tables, plus 90,112 bytes for the old tables during replacement. After resizing, the collector owned 232,194 bytes by this accounting. The macOS resident high-water figures also reflect executable pages, allocator granularity, stack and shared libraries. They cannot be summed with the component figures. The five runs varied by up to 112 KiB in final RSS within a method. [Allocator and resize accounting](../cfrac104/fused.c) · [All per-method samples](service_memory.tsv)

## Verification and reproduction

The counted executable records every extra accepted row. Independent Python integers recompute |(Ax+B)²−kN|, reconstruct it from the listed primes including A, prove the residual degree, check primality of q, verify canonical anchor selection and compare counts for every row across all policies. In 16-anchor double mode 394,557 progression positions yielded 7,799 score-qualified inspections, 866 new single rows and 6,798 double rows. The 12 square loops in the two double-prime runs count admissions across policies. No inspected norm exceeded the exact post-anchor 64-bit capacity on these two cohorts. The trace verifies accepted relations and final output, while the independent all-position oracle considers the larger family of rows that a selective score gate may miss. [Verification](service_check.py) · [Per-input counts](service_audit.tsv) · [Public input manifest](service_inputs.tsv)

From the repository root, use the pinned YAFU checkout and GMP/FLINT/MPFR prefixes described for the classical multiplier benchmark. The PARI argument below is the library path. Build outputs live outside the source tree.

```sh
out=/tmp/asal-anchored-dlp
mkdir -p "$out"
python3 -B factorization/allrelations104/service_inputs.py "$PARI_LIBRARY" > "$out/inputs.tsv"
python3 -B factorization/lp104/multiplier_build.py "$YAFU_SRC" "$out/refs" "$GMP_PREFIX" "$FLINT_PREFIX" "$MPFR_PREFIX"
python3 -B factorization/allrelations104/service_build.py "$YAFU_SRC" "$out/live" "$out/refs" "$GMP_PREFIX" "$FLINT_PREFIX" "$MPFR_PREFIX"
python3 -B factorization/allrelations104/service_build.py "$YAFU_SRC" "$out/audit" "$out/refs" "$GMP_PREFIX" "$FLINT_PREFIX" "$MPFR_PREFIX" --audit --verify
"$out/live/bench" < "$out/inputs.tsv" > "$out/times.tsv"
python3 -B factorization/allrelations104/service_check.py "$out/audit/bench" "$out/inputs.tsv" > "$out/work.tsv"
python3 -B factorization/allrelations104/service_report.py "$out/inputs.tsv" "$out/work.tsv" "$out/times.tsv" > "$out/summary.tsv"
```


For the separate Darwin memory pass use the following build. Each child prints one data row. The recorded table numbers the five repetitions from 0 and rotates method order between repetitions.

```sh
python3 -B factorization/allrelations104/service_build.py "$YAFU_SRC" "$out/memory" "$out/refs" "$GMP_PREFIX" "$FLINT_PREFIX" "$MPFR_PREFIX" --memory
printf 'repeat\t'
"$out/memory/bench" --header
for rep in 0 1 2 3 4; do
    for index in 0 1 2 3 4 5 6 7; do
        printf '%s\t' "$rep"
        "$out/memory/bench" "$(( (index + rep) % 8 ))" < "$out/inputs.tsv"
    done
done
```
