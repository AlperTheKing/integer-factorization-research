#!/bin/sh
# Run here with shared objects prepared by ../forms104/bench_build.sh.
set -eu
if [ "$#" -lt 2 ]; then echo 'usage: sh bench_build.sh FORMS_BUILD OUTPUT_DIR [POLICY_INCLUDE EXTRA_SOURCES...]' >&2; exit 2; fi
: "${GMP_PREFIX:?}" "${FLINT_PREFIX:?}" "${MPFR_PREFIX:?}" "${PARI_PREFIX:?}" "${YAFU_SRC:?}"
forms=$1
out=$2
shift 2
mkdir -p "$out"
if [ "$#" -gt 0 ]; then
    inc=$1
    shift
    set -- "-DCOLLISION_COMPARE_INCLUDE=\"$inc\"" "$@"
else
    set -- stage.c form.c ../hyper104/bsgs.c
fi
old=../batch104
"${CC:-cc}" -std=gnu11 -O3 -Wall -Wextra -Werror -DBATCH104_PORTFOLIO -DBATCH104_MIX -DBATCH104_QS -DBATCH104_ECM \
    -I. "-I$FLINT_PREFIX/include" "-I$PARI_PREFIX/include" "-I$MPFR_PREFIX/include" "-I$GMP_PREFIX/include" \
    "-I$YAFU_SRC/factor/gmp-ecm" "-I$YAFU_SRC/factor/kmpqs" "-I$YAFU_SRC/arith/limb" "-I$YAFU_SRC/include" "-I$YAFU_SRC/ytools" \
    "$@" bench.c "$old/back.c" "$old/batch.c" "$old/proof.c" "$old/buchstab.c" "$old/ecm.c" "$old/qs_policy.c" \
    "$forms/qs.o" "$forms/moment.o" "$forms"/ecm/*.o "$forms/kernels/kmpqs1.o" "$forms/kernels/kmpqs3.o" "$forms/kernels/stock/libasal_kmpqs.a" \
    "-L$FLINT_PREFIX/lib" "-L$GMP_PREFIX/lib" "-L$PARI_PREFIX/lib" -lflint -lpari -lgmp -lm -o "$out/bench"
