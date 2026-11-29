#!/bin/sh
# Use the same pinned scalar MPQS objects as the multiplier and quadratic-form studies.
set -eu
if [ "$#" != 2 ]; then echo 'usage: sh bench_build.sh FORMS_BENCH_BUILD_DIR OUTPUT_BINARY' >&2; exit 2; fi
: "${GMP_PREFIX:?}" "${FLINT_PREFIX:?}" "${MPFR_PREFIX:?}" "${PARI_PREFIX:?}" "${YAFU_SRC:?}"
out=$1
binary=$2
old=../batch104
set -- -std=gnu11 -O3 -Wall -Wextra -Werror -DBATCH104_PORTFOLIO -DBATCH104_MIX -DBATCH104_QS -DBATCH104_ECM \
    "-I$FLINT_PREFIX/include" "-I$PARI_PREFIX/include" "-I$MPFR_PREFIX/include" "-I$GMP_PREFIX/include" \
    "-I$YAFU_SRC/factor/gmp-ecm" "-I$YAFU_SRC/factor/kmpqs" "-I$YAFU_SRC/arith/limb" "-I$YAFU_SRC/include" "-I$YAFU_SRC/ytools"
"${CC:-cc}" "$@" bench.c stage.c "$old/back.c" "$old/batch.c" "$old/proof.c" "$old/buchstab.c" "$old/ecm.c" \
    "$old/qs_policy.c" "$out/qs.o" "$out/moment.o" "$out"/ecm/*.o "$out/kernels/kmpqs1.o" \
    "$out/kernels/kmpqs3.o" "$out/kernels/stock/libasal_kmpqs.a" \
    "-L$FLINT_PREFIX/lib" "-L$GMP_PREFIX/lib" "-L$PARI_PREFIX/lib" -lflint -lpari -lgmp -lm -o "$binary"
