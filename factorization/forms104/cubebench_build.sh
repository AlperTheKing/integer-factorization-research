#!/bin/sh
# Run after bench_build.sh. Link the same MPQS/ECM controls and scalar word arithmetic.
set -eu
if [ "$#" != 1 ]; then echo 'usage: sh cubebench_build.sh BENCH_BUILD_DIR' >&2; exit 2; fi
: "${FLINT_PREFIX:?}" "${GMP_PREFIX:?}" "${MPFR_PREFIX:?}" "${PARI_PREFIX:?}" "${YAFU_SRC:?}"
out=$1
old=../batch104
set -- -std=gnu11 -O3 -Wall -Wextra -Werror -DBATCH104_PORTFOLIO -DBATCH104_MIX -DBATCH104_QS -DBATCH104_ECM \
       -DWORDFORM_SHORT "-I$FLINT_PREFIX/include" "-I$MPFR_PREFIX/include" "-I$PARI_PREFIX/include" \
       "-I$GMP_PREFIX/include" "-I$YAFU_SRC/factor/gmp-ecm" "-I$YAFU_SRC/factor/kmpqs" \
       "-I$YAFU_SRC/arith/limb" "-I$YAFU_SRC/include" "-I$YAFU_SRC/ytools"
"${CC:-cc}" "$@" cubebench.c cube.c strong.c stage.c wordform.c "$old/back.c" "$old/batch.c" "$old/proof.c" \
    "$old/buchstab.c" "$old/ecm.c" "$old/qs_policy.c" "$out/qs.o" "$out/moment.o" "$out"/ecm/*.o \
    "$out/kernels/kmpqs1.o" "$out/kernels/kmpqs3.o" "$out/kernels/stock/libasal_kmpqs.a" \
    "-L$FLINT_PREFIX/lib" "-L$PARI_PREFIX/lib" "-L$GMP_PREFIX/lib" -lflint -lpari -lgmp -lm -o "$out/cubebench"
