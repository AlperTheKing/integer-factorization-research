#!/bin/sh
set -eu
if [ "$#" != 2 ]; then echo 'usage: sh fusion_cost_build.sh MULTIPLIER_BUILD_DIR OUTPUT' >&2; exit 2; fi
: "${GMP_PREFIX:?}" "${FLINT_PREFIX:?}" "${MPFR_PREFIX:?}" "${YAFU_SRC:?}"
objs=$1
"${CC:-cc}" -std=gnu11 -Wall -Wextra -Werror -O3 -DKMPQS_NO_SIMD \
    "-I$FLINT_PREFIX/include" "-I$GMP_PREFIX/include" "-I$MPFR_PREFIX/include" \
    "-I$YAFU_SRC/factor/kmpqs" "-I$YAFU_SRC/arith/limb" "-I$YAFU_SRC/include" "-I$YAFU_SRC/ytools" \
    fusion_cost.c "$objs/kmpqs1.o" "$objs/kmpqs3.o" "$objs/stock/libasal_kmpqs.a" \
    "-L$GMP_PREFIX/lib" "-L$FLINT_PREFIX/lib" -lflint -lgmp -lm -o "$2"
