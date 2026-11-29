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

A frozen native callback with entry point `codex_factor` returns a 64-bit unsigned factor or zero. Its arguments are the high and low unsigned 64-bit words of N. The runner performs the division and proves both factors. Python callbacks may return None, zero, one proper divisor, or both prime factors as a tuple. For a final run, use the exact JSON roster frozen after all three investigators have submitted. It supplies the names, roles, executable artifacts, entry points and expected checksums. Relative artifact paths resolve from its directory. The roster hash binds the bytes of the JSON file, including its ordering. Record that hash before opening the panel.

The top-level fields are `schema` (the literal `asal-three-investigator-v1`), `reference_sha256` and `candidates`. Each candidate object contains `name`, `role`, `kind` (`native` or `python`), `path`, `entry` and `sha256`. An optional `dependencies` array lists objects with `path` and `sha256` for nonstandard companion modules, native helpers or input-independent data. Declare every algorithm-specific dependency. The baseline system libraries and exact build settings belong in the implementation record. The required roles are `codex-primary`, `codex-secondary`, `neon-primary` and `fable-primary`. Additional frozen comparison implementations receive their own unique investigator-prefixed roles. Include the actual Fable submission when its digest is available. All SHA-256 values are lowercase hexadecimal. Candidate names, roles and artifact/entry pairs must be unique.

```sh
python3 -B compare_roster.py "$ROSTER" "$out/reference.dylib"
python3 -B compare_run.py "$out/reference.dylib" "$out/inputs.tsv" --roster "$ROSTER" > "$out/raw.tsv"
python3 -B compare_report.py "$out/inputs.tsv" "$out/raw.tsv" "$out/summary.tsv" --roster "$ROSTER"
python3 -B compare_memory.py "$out/reference.dylib" "$out/inputs.tsv" --roster "$ROSTER" > "$out/memory.tsv"
```

The first command validates artifact files without loading them or opening the panel. For portable relocation, the timed CLI can instead receive an explicit `--candidate NAME KIND FILE ENTRY` for every listed candidate; the identities and hashes must still match exactly. The final reporter checks the attestation, the individual library/source load records, all required candidate and control names, and the full sample matrix. Public timed experiments with an ad hoc roster must opt in with `--exploratory` in the runner and reporter. They are labelled separately. The small regression fixture uses temporary dummy artifacts and previously published labels and does not time factorization.

```sh
python3 -B compare_roster_check.py "$out/reference.dylib"
```

For a small public smoke panel in the same format, `--check-only` exercises the common code without factoring timers. In the timed ledger, `candidate_hit` counts a native or Python callback's own successful factorization. On a miss the classical MPQS is attempted; `flint_fallback` counts its own failures that required a second fallback. On a complete MPQS variant exposed as a factor function, “candidate hit” means the entire variant completed. The row consequently does not establish that its optional new step alone found the divisor. The memory trial uses a fresh process per complete service, including any extra state needed to preserve a warm fallback. [Shared native output verifier](compare_reference.c)
