#!/bin/sh
# Invoke from adic104; arguments are the classical object directory, the new
# object directory, and the output executable. An optional fourth argument is
# a replacement modes header and optional fifth+ arguments are extra objects.
set -eu
if [ "$#" -lt 3 ]; then echo 'usage: sh bench_build.sh CLASSICAL_OBJECTS NEW_OBJECTS BINARY [MODES_HEADER [EXTRA_OBJECT ...]]' >&2; exit 2; fi
: "${GMP_PREFIX:?}" "${FLINT_PREFIX:?}" "${MPFR_PREFIX:?}" "${PARI_PREFIX:?}" "${YAFU_SRC:?}"
classical=$1
native=$2
binary=$3
shift 3
modes=${1:-bench_modes.h}
if [ "$#" -gt 0 ]; then shift; fi
"${CC:-cc}" -std=gnu11 -O3 -Wall -Wextra -Werror -DKMPQS_NO_SIMD "-DBENCH_MODES_HEADER=\"$modes\"" \
    "-I$GMP_PREFIX/include" "-I$FLINT_PREFIX/include" "-I$PARI_PREFIX/include" "-I$MPFR_PREFIX/include" \
    "-I$YAFU_SRC/factor/kmpqs" "-I$YAFU_SRC/arith/limb" "-I$YAFU_SRC/include" "-I$YAFU_SRC/ytools" \
    bench.c ../batch104/back.c ../batch104/proof.c "$native/ad_kmpqs1.o" "$native/ad_kmpqs3.o" \
    "$native/native_adic.o" "$@" "$classical/kmpqs1.o" "$classical/kmpqs3.o" "$classical/stock/libasal_kmpqs.a" \
    "-L$FLINT_PREFIX/lib" "-L$GMP_PREFIX/lib" "-L$PARI_PREFIX/lib" -lflint -lpari -lgmp -lm -o "$binary"
