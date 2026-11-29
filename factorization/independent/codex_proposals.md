# Frozen Codex factorization proposals

Both methods accept only an odd synthetic balanced semiprime of 72–104 bits, as two 64-bit limbs. A library returns one 64-bit factor, or zero when its native kernel fails. The common harness proves the prime pair, including the cofactor, and handles any miss using its independently configured reference. Each candidate initializes separate small and large native contexts when the dynamic library loads. It reconstructs N, chooses its multiplier, sets up its polynomial family, runs its selected sieve, retries as appropriate and extracts a factor anew on each invocation. The adapter caches no factor or input-specific parameter for use on later inputs. [Comparison protocol](compare_protocol.md) · [Adapter](codex_adapter.c)

| Candidate | Fixed policy | Small / large native context bytes | Extra total native context bytes vs reference |
|---|---|---:|---:|
| Primary, codex-dyadic | Scalar classical-scored MPQS, compressed dyadic-only scoring (mode 6), zero threshold tightening | 126,056 / 542,744 | 10,592 |
| Secondary, codex-even-every2 | Scalar classical-scored MPQS, even-Q lane stored in place, full sieve on every second polynomial within each native attempt | 155,584 / 574,320 | 71,696 |
| Direct reference | Scalar classical-scored MPQS | 120,760 / 537,448 | 0 |

The first corrects the stock approximation for the 2-adic valuation with exact scores capped at valuation 10. It preserves the standard odd-prime treatment and other native choices. The second evaluates the arithmetic progression where 8 divides Q on odd-numbered polynomials and the full interval on even-numbered polynomials. It uses the native retry and matrix policies. Both proposals derive from earlier evaluations on public synthetic cohorts. They use private recompilations of the same pinned upstream Kleinjung MPQS code as the reference. [Dyadic arithmetic](../adic104/native_notes.md) · [Progression and schedule](../window104/stride_protocol.md)

The sizes include the direct allocations for the two native context structures. All three methods require their native auxiliary sieve and relation allocations. The common fallback uses a separate reference context for each candidate service; its allocation is additional to the candidate's two native contexts. The reference-only service uses one direct reference context. The driver measures library load including the constructors as a cold cost. The adapted routines are single-threaded and export only codex_factor, so the two loaded libraries and reference cannot share their internal kernel tables or state. The two input limbs are marshalled to GMP inside each invocation. [Resource protocol and controls](compare_protocol.md) · [Context size measurement](codex_sizes.py)

## Freeze record

The binary SHA-256 digests on the arm64 test machine are below. The adapters were frozen before the candidate authors saw any holdout cases or timing. Implementation parameters were fixed using earlier studies. Each adapter correctly split all 132 public window-panel semiprimes in a fresh process. Each also returned zero on the published prime 2⁸⁹−1 and on both out-of-range checks. The common driver accepted both libraries in a two-width public smoke test. [Public test](codex_smoke.py) · [Public numbers](../results/window104-bench-inputs.tsv)

| Artifact | SHA-256 |
|---|---|
| codex-dyadic.so | 145fe5655c8ebea145df8e8855bfc32b47f78ee3b32c1132b46ff5bed8744dde |
| codex-even-every2.so | fc31d36bec3428204f4abe162078b3b2562430139d57e5492904fbfb93d2a907 |
| codex_adapter.c | 6de7f3ab05e701398dc35b27b4c49bb2558dca259cc48caa17dba6fae9460b07 |
| codex_build.sh | f35c0bc381c6edcab3585bdf5cb54540eb763255814257a996d31e5f545ddbf2 |

## Rebuild

Set the toolchain prefixes as in the window and dyadic benchmark instructions. YAFU must match revision aa04cda61605377f0bc1ea12c167d45aa9ebe0d0. Run in this directory. Build output, including the generated upstream sources, stays outside the source tree. A fresh build regenerated all four timed kernel C files and object files byte for byte and passed the 132-input smoke test. On Darwin the linker records the library output path in its install name, so moving the build to a different directory changes the final DSO digest.

```sh
out=/tmp/asal-independent-codex-reproduce
mkdir -p "$out"
python3 -B ../lp104/multiplier_build.py "$YAFU_SRC" "$out/ref" "$GMP_PREFIX" "$FLINT_PREFIX" "$MPFR_PREFIX"
python3 -B ../adic104/native_build.py "$YAFU_SRC" "$out/dyadic-state" "$GMP_PREFIX" "$FLINT_PREFIX" "$MPFR_PREFIX"
(cd ../adic104 && python3 -B bench_sensitivity.py "$out/ref" "$out/dyadic-state" "$out/dyadic-silent")
python3 -B ../window104/stride_build.py --followup "$out/stride" "$out/ref"
sh codex_build.sh "$out/ref" "$out/dyadic-silent" "$out/dyadic-state" "$out/stride" "$out/dso"
python3 -B codex_smoke.py "$out/dso"
python3 -B codex_sizes.py "$out/ref" "$out/dyadic-silent" "$out/dyadic-state" "$out/stride"
```
