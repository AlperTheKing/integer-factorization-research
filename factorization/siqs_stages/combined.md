# Combining the retained scalar TIFA service with signed-half scoring

Both single-worker archives start from the retained scalar TIFA 0.5.2 package. Each replaces its sieve translation unit and adds the paired Rust object. The other 50 object members match the retained archive byte for byte, including the Rust scanner, final candidate-batch policy, existing individual signed fills, native SIQS relation collector and default dispatcher. The builder also verifies the new archive's entire member list. [Build script](combined_build.py) · [Build commands and hashes](combined_build.json)

The **all** variant computes both signed halves together whenever the original geometry is a single nonbucketed chunk. The **above** variant adds the existing retained predicate. If the retained service would use its specialized signed fill, that path runs. Otherwise the eligible chunk uses the paired kernel. The retained predicate has a limit of 1,024 entries in the factor base. Neither variant consults input labels, factor widths, measurements or precomputed case choices. The retained solver stores its per-prime hit counts after its sieve structure. The combined allocation places those counts after the per-sieve buffer state with the required alignment. [Retained package](../tifa104/release052_package.md) · [Paired state and invariants](paired.md)

| K/L correctness checks | All eligible | Above retained cutoff |
|---|---:|---:|
| Verified complete outputs, production and diagnostic | 128 | 128 |
| Final A4 checks | 704 | 704 |
| Signed pairs checked | 35,263 | 30,393 |
| Independently checked visible bytes | 2,303,356,184 | 1,991,835,648 |
| Negative halves discarded before consumption | 15 | 5 |
| Existing retained single-chunk fills used | 0 | 9,730 |
| Contexts that used pairing | 28 | 11 |

Both variants processed the same 64 unconditional 192–204-bit K/L integers and returned their independently verified complete factor vectors without a PARI fallback. `python3 -B combined_build.py` writes the two separate archives and their regular `tifafull` drivers. `python3 -B combined_check.py` replays the correctness checks. [Check code](combined_check.py) · [Validation receipts](combined_check.json)
