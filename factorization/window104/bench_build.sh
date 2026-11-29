#!/bin/sh
# Build with the five standard factoring library/source prefixes in the environment.
set -eu
if [ "$#" -lt 3 ] || [ "$#" -gt 4 ]; then echo 'usage: bench_build.sh CLASSICAL_OBJECT_DIR WINDOW_OBJECT_DIR BINARY [--replay]' >&2; exit 2; fi
: "${GMP_PREFIX:?}" "${FLINT_PREFIX:?}" "${MPFR_PREFIX:?}" "${PARI_PREFIX:?}" "${YAFU_SRC:?}"
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
ref=$1
win=$2
binary=$3
case "${4:-}" in
    --replay) set -- -DWINDOW_REPLAY ;;
    '') set -- ;;
    *) echo 'expected --replay' >&2; exit 2 ;;
esac
"${CC:-cc}" -std=gnu11 -O3 -Wall -Wextra -Werror -DKMPQS_NO_SIMD -DADIC_SENSITIVITY \
    "$@" \
    "-DBENCH_MODES_HEADER=\"$here/bench_modes.h\"" "-I$here" \
    "-I$GMP_PREFIX/include" "-I$FLINT_PREFIX/include" "-I$PARI_PREFIX/include" "-I$MPFR_PREFIX/include" \
    "-I$YAFU_SRC/factor/kmpqs" "-I$YAFU_SRC/arith/limb" "-I$YAFU_SRC/include" "-I$YAFU_SRC/ytools" \
    "$here/../adic104/bench.c" "$here/../batch104/back.c" "$here/../batch104/proof.c" \
    "$win/ad_kmpqs1.o" "$win/ad_kmpqs3.o" "$win/silent_kmpqs1.o" "$win/silent_kmpqs3.o" "$win/native_window.o" \
    "$ref/kmpqs1.o" "$ref/kmpqs3.o" "$ref/stock/libasal_kmpqs.a" \
    "-L$FLINT_PREFIX/lib" "-L$GMP_PREFIX/lib" "-L$PARI_PREFIX/lib" -lflint -lpari -lgmp -lm -o "$binary"
