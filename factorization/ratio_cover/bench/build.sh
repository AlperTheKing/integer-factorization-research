#!/bin/sh
set -eu
base=$(cd "$(dirname "$0")" && pwd)
: "${FLINT_PREFIX:=/tmp/asal-flint-dev/prefix}"
: "${A4_LIB:=/tmp/pairproof-a4-01}"
: "${GMP_PREFIX:=/opt/homebrew/opt/gmp}"
: "${EDWARDS_OBJECT:=/tmp/asal-word56-microecm-edw.o}"
: "${PM1_OBJECT:=/tmp/asal-word56-micropm1.o}"
: "${OUTPUT:=/tmp/ratio-cover-bench}"
if [ "${LEGACY_ROWS:-}" = 1 ]; then set -- --cfg legacy_rows; fi
rustc "$@" --edition 2021 -C opt-level=3 -C target-cpu=generic -C no-vectorize-loops -C no-vectorize-slp \
  -D warnings "$base/bench.rs" -L "native=$FLINT_PREFIX/lib" -L "native=$A4_LIB" \
  -L "native=$GMP_PREFIX/lib" -l gmp -C "link-arg=-Wl,-rpath,$A4_LIB" \
  -C "link-arg=$EDWARDS_OBJECT" -C "link-arg=$PM1_OBJECT" -o "$OUTPUT"
