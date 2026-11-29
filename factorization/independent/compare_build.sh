#!/bin/sh
# Build the in-process reference from classical scored objects at the pinned revision.
set -eu
: "${YAFU_SRC:?}" "${GMP_PREFIX:?}" "${FLINT_PREFIX:?}" "${MPFR_PREFIX:?}"
src=$(cd "$(dirname "$0")" && pwd)
ref=${1:?classical-object-directory}
out=${2:?output-library}
if [ "$(git -C "$YAFU_SRC" rev-parse HEAD)" != aa04cda61605377f0bc1ea12c167d45aa9ebe0d0 ]; then
    echo "wrong YAFU revision" >&2
    exit 1
fi
git -C "$YAFU_SRC" diff --quiet HEAD
"${CC:-cc}" -std=gnu11 -O3 -Wall -Wextra -Werror -fPIC -shared \
    "-I$YAFU_SRC/factor/kmpqs" "-I$GMP_PREFIX/include" "-I$FLINT_PREFIX/include" "-I$MPFR_PREFIX/include" \
    "$src/compare_reference.c" "$ref/kmpqs1.o" "$ref/kmpqs3.o" "$ref/stock/libasal_kmpqs.a" \
    "-L$FLINT_PREFIX/lib" "-L$GMP_PREFIX/lib" -lflint -lgmp -lm -o "$out"
