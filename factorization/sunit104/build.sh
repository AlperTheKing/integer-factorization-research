#!/bin/sh
# One output binary plus a native siqs.tuning runtime file when SUNIT_GRID_DIR is unset.
# SUNIT_TIFA_BUILD points to a built TIFA 0.5.1 source/build tree and
# SUNIT_TIFA_ARCHIVE to the expanded libtifa-fast.a. SUNIT_GMP, SUNIT_MPFR and
# SUNIT_FLINT select dependency prefixes. Set CC and RUSTC to select the compilers.
# At run time, SUNIT_GRID_DIR may point to a directory containing the exact
# archived grid named siqs.tuning. Inputs from 72 through 104 bits use it.
# Other sizes use the built-in policy through TIFA's explicit empty override.
set -eu
if [ "$#" -gt 1 ]; then echo "usage: sh build.sh [output-binary]" >&2; exit 2; fi
here=$(CDPATH='' cd "$(dirname "$0")" && pwd)
output=${1:-/tmp/sunit104-search}
outdir=$(CDPATH='' cd "$(dirname "$output")" && pwd)
output="$outdir/$(basename "$output")"
stock=${SUNIT_TIFA_BUILD:-/private/tmp/asal-hasse104-tifa-build1}
archive=${SUNIT_TIFA_ARCHIVE:-/private/tmp/tifa104-expanded-lib/libtifa-fast.a}
gmp=${SUNIT_GMP:-/opt/homebrew/opt/gmp}
mpfr=${SUNIT_MPFR:-/opt/homebrew/opt/mpfr}
flint=${SUNIT_FLINT:-/private/tmp/asal-flint-dev/prefix}
cc=${CC:-clang}
rust=${RUSTC:-rustc}
canonical="$here/../tifa104/tune-grid.tuning"
if [ -z "${SUNIT_GRID_DIR:-}" ]; then
    grid="$output.tuning"
    mkdir -p "$grid"
    if [ ! -e "$grid/siqs.tuning" ]; then cp "$canonical" "$grid/siqs.tuning"; fi
else
    grid=$(CDPATH='' cd "$SUNIT_GRID_DIR" && pwd)
fi
if ! cmp -s "$canonical" "$grid/siqs.tuning"; then
    echo "expected the archived official grid in $grid/siqs.tuning" >&2
    exit 1
fi
work=$(mktemp -d "${TMPDIR:-/tmp}/sunit104-build.XXXXXXXX")
trap 'rm -rf "$work"' EXIT
python3 - "$canonical" "$grid" "$archive" "$work/reference_config.h" <<'PY'
import hashlib, json, pathlib, subprocess, sys
source, grid, archive, header = map(pathlib.Path,sys.argv[1:])
table=source.read_bytes()
if hashlib.sha256(table).hexdigest()!="1343631adb817a7999b7786723111bb188d3c6eeb0cbc17d6300ccb7ef852013":
    raise SystemExit("unexpected official grid bytes")
members=subprocess.check_output(["ar","t",archive],text=True).splitlines()
for member in ("negative.o","fill.o","scan.o","tail.o","siqs_sieve.c.o","siqs.c.o"):
    if members.count(member)!=1:
        raise SystemExit(f"expected exactly one expanded-package member {member}")
header.write_text("#define SUNIT_DEFAULT_GRID_DIR "+json.dumps(str(grid))+"\n"
                  +"static const unsigned char sunit_grid_bytes[] = {"
                  +",".join(map(str,table))+"};\n")
print(f"TIFA archive SHA-256 {hashlib.sha256(archive.read_bytes()).hexdigest()}",file=sys.stderr)
PY
src="$stock/tifa_factor-0.5.1/lib"
for unit in arithmetic reference; do
    "$cc" -O3 -DNDEBUG -std=c11 -fno-vectorize -fno-slp-vectorize \
      -I"$work" -I"$stock/build" -I"$src/algo/include" -I"$src/utils/include" \
      -I"$src/data/include" -I"$gmp/include" -I"$mpfr/include" -I"$flint/include" \
      -c "$here/$unit.c" -o "$work/$unit.o"
done
"$rust" --edition=2021 -O -C target-cpu=generic -C no-vectorize-loops -C no-vectorize-slp \
  "$here/search.rs" -C "link-arg=$work/arithmetic.o" -C "link-arg=$work/reference.o" \
  -C "link-arg=$archive" -C "link-arg=-L$flint/lib" -C link-arg=-lflint \
  -C "link-arg=-L$mpfr/lib" -C link-arg=-lmpfr \
  -C "link-arg=-L$gmp/lib" -C link-arg=-lgmp -C link-arg=-lpthread -C link-arg=-lm \
  -o "$output"
printf '%s\n' "$output"
