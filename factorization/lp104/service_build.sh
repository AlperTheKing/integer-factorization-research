#!/bin/sh
set -eu
if [ "$#" != 1 ]; then echo 'usage: sh service_build.sh BUILD_DIR' >&2; exit 2; fi
: "${GMP_PREFIX:?}" "${FLINT_PREFIX:?}" "${MPFR_PREFIX:?}" "${PARI_PREFIX:?}" "${YAFU_SRC:?}"
out=$1
old=../batch104
python3 -B multiplier_build.py "$YAFU_SRC" "$out/kernels" "$GMP_PREFIX" "$FLINT_PREFIX" "$MPFR_PREFIX"
sh "$old/build_ecm.sh" "$YAFU_SRC" "$out/ecm" "$GMP_PREFIX/include"
set -- -std=gnu11 -O3 -Wall -Wextra -Werror -DBATCH104_MIX -DBATCH104_QS -DBATCH104_ECM \
    -DPORTFOLIO_MOMENT "-I$FLINT_PREFIX/include" "-I$MPFR_PREFIX/include" "-I$PARI_PREFIX/include" \
    "-I$GMP_PREFIX/include" "-I$YAFU_SRC/factor/gmp-ecm" "-I$YAFU_SRC/factor/kmpqs" \
    "-I$YAFU_SRC/arith/limb" "-I$YAFU_SRC/include" "-I$YAFU_SRC/ytools"
"${CC:-cc}" "$@" -Dkmpqs_factor_ctx=service_kmpqs_factor_ctx -c "$old/qs.c" -o "$out/qs.o"
set -- "$@" service.c "$old/back.c" "$old/batch.c" "$old/proof.c" "$old/buchstab.c" \
    "$old/ecm.c" "$old/qs_policy.c" "$out/qs.o" "$out"/ecm/*.o "$out/kernels/kmpqs1.o" \
    "$out/kernels/kmpqs3.o" "$out/kernels/stock/libasal_kmpqs.a" \
    "-L$FLINT_PREFIX/lib" "-L$PARI_PREFIX/lib" "-L$GMP_PREFIX/lib" -lflint -lpari -lgmp -lm
"${CC:-cc}" "$@" ../portfolio104/bench.c -o "$out/service"
"${CC:-cc}" "$@" service_check.c -o "$out/service-check"
