# Running the blinded factorization comparison

The public interface takes a composite between 72 and 104 bits and returns two independently checked prime factors. The runner supports a native library exporting a factor-only C function and a Python module exporting a one-integer function. An input-independent library constructor or optional callback-specific init and clear hooks can manage a reusable workspace. The runner records load and initialization times, independently permutes the input order between sweeps and charges complete per-input work and reference fallback. [Protocol and seed commitment](compare_protocol.md)

From this directory, set `GMP_PREFIX`, `FLINT_PREFIX`, `MPFR_PREFIX`, `PARI_PREFIX` and `YAFU_SRC` to the pinned builds. Set the loader search path for GMP, FLINT and PARI as needed for this host. The classical objects are generated from the clean pinned upstream revision using the project's classical Pomerance score. A linked checksum for every candidate is recorded at the beginning of the raw ledger.

```sh
out=/tmp/asal-independent-reproduction
mkdir -p "$out"
python3 -B ../lp104/multiplier_build.py "$YAFU_SRC" "$out/ref" "$GMP_PREFIX" "$FLINT_PREFIX" "$MPFR_PREFIX"
sh compare_build.sh "$out/ref" "$out/reference.dylib"
python3 -B compare_inputs.py "$SEED_FILE" --gp "$PARI_PREFIX/bin/gp" > "$out/inputs.tsv"
```

A frozen native callback with entry point `codex_factor` returns a 64-bit unsigned factor or zero. Its arguments are the high and low unsigned 64-bit words of N. The runner performs the division and proves both factors. Python callbacks may return None, zero, one proper divisor, or both prime factors as a tuple. The following commands illustrate one registered implementation; append other frozen candidates using further `--candidate` arguments.

```sh
python3 -B compare_run.py "$out/reference.dylib" "$out/inputs.tsv" \
  --candidate example native "$CANDIDATE_LIBRARY" codex_factor > "$out/raw.tsv"
python3 -B compare_report.py "$out/inputs.tsv" "$out/raw.tsv" "$out/summary.tsv"
python3 -B compare_memory.py "$out/reference.dylib" "$out/inputs.tsv" \
  --candidate example native "$CANDIDATE_LIBRARY" codex_factor > "$out/memory.tsv"
```

For a small public smoke panel in the same format, `--check-only` exercises the common code without factoring timers. In the timed ledger, `candidate_hit` counts a native or Python callback's own successful factorization. On a miss the classical MPQS is attempted; `flint_fallback` counts its own failures that required a second fallback. On a complete MPQS variant exposed as a factor function, “candidate hit” means the entire variant completed. The row consequently does not establish that its optional new step alone found the divisor. The memory trial uses a fresh process per complete service, including any extra state needed to preserve a warm fallback. [Shared native output verifier](compare_reference.c)
