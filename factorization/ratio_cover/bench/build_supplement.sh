#!/bin/sh
set -eu
base=$(cd "$(dirname "$0")" && pwd)
: "${YAFU_SOURCE:=/tmp/asal-factor56-yafu}"
: "${FLINT_PREFIX:=/tmp/asal-flint-dev/prefix}"
: "${A4_LIB:=/tmp/pairproof-a4-01}"
: "${GMP_PREFIX:=/opt/homebrew/opt/gmp}"
: "${EDWARDS_OBJECT:=/tmp/asal-word56-microecm-edw.o}"
: "${PM1_OBJECT:=/tmp/asal-word56-micropm1.o}"
: "${OUTPUT:=/tmp/ratio-cover-supplement}"
builddir=$(mktemp -d)
python3 - "$YAFU_SOURCE/factor/LehmanClean.c" "$builddir/lehman.c" <<'PY'
import sys,hashlib
from pathlib import Path
src=Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(src).hexdigest() == '1a91b84c0f651500b03a456ae29b04eaf15e22aab9bcd8eb740c51ce64bf5198'
# Drop upstream standalone main and its demonstrator messages in the library build.
src=src.decode().split('\nmain(){',1)[0].replace('#include <stdio.h>','#include <stdio.h>\n#define printf(...) ((void)0)')
Path(sys.argv[2]).write_text(src)
PY
cc -std=gnu11 -O3 -DNDEBUG -fno-vectorize -fno-slp-vectorize -c "$builddir/lehman.c" -o "$builddir/lehman.o"
if [ "${SPECIALIST:-}" = 1 ]; then set -- --cfg specialist; fi
if [ "${LOCATION:-}" = 1 ]; then set -- --cfg specialist --cfg location; fi
if [ "${TRAINING_LAW:-}" = 1 ]; then set -- --cfg specialist --cfg training_law; fi
if [ "${LEGACY_ROWS:-}" = 1 ]; then set -- "$@" --cfg legacy_rows; fi
rustc "$@" --edition 2021 -C opt-level=3 -C target-cpu=generic -C no-vectorize-loops -C no-vectorize-slp \
  -D warnings "$base/supplement.rs" -L "native=$FLINT_PREFIX/lib" -L "native=$A4_LIB" \
  -L "native=$GMP_PREFIX/lib" -l gmp -C "link-arg=-Wl,-rpath,$A4_LIB" \
  -C "link-arg=$EDWARDS_OBJECT" -C "link-arg=$PM1_OBJECT" -C "link-arg=$builddir/lehman.o" -o "$OUTPUT"
