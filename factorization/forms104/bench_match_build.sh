#!/bin/sh
# Reuse the regular build's pinned native archives and its unchanged qs.o.
set -eu
if [ "$#" != 1 ]; then echo 'usage: sh bench_match_build.sh BENCH_BUILD_DIR' >&2; exit 2; fi
: "${GMP_PREFIX:?}" "${FLINT_PREFIX:?}" "${MPFR_PREFIX:?}" "${PARI_PREFIX:?}" "${YAFU_SRC:?}"
out=$1
old=../batch104
set -- -std=gnu11 -O3 -Wall -Wextra -Werror -DBATCH104_PORTFOLIO -DBATCH104_MIX -DBATCH104_QS -DBATCH104_ECM \
       "-I$FLINT_PREFIX/include" "-I$MPFR_PREFIX/include" "-I$PARI_PREFIX/include" "-I$GMP_PREFIX/include" \
       "-I$YAFU_SRC/factor/gmp-ecm" "-I$YAFU_SRC/factor/kmpqs" "-I$YAFU_SRC/arith/limb" \
       "-I$YAFU_SRC/include" "-I$YAFU_SRC/ytools"
"${CC:-cc}" "$@" -Dservice=moment_service -Dservice_name=moment_service_name \
    -Dservice_kmpqs_factor_ctx=match_actual_kmpqs -c ../lp104/service.c -o "$out/match_moment.o"
"${CC:-cc}" "$@" -Decm_rough_prime=match_rough_prime -DFORMS_MATCHED_BENCH -c bench.c -o "$out/match_front.o"
"${CC:-cc}" "$@" -Decm_rough_prime=match_rough_prime -c "$old/qs_policy.c" -o "$out/match_policy.o"
"${CC:-cc}" "$@" bench_match.c stage.c wordform.c mix.c "$old/back.c" "$old/batch.c" "$old/proof.c" \
    "$old/buchstab.c" "$old/ecm.c" "$out/qs.o" "$out/match_moment.o" "$out/match_front.o" "$out/match_policy.o" \
    "$out"/ecm/*.o "$out/kernels/kmpqs1.o" "$out/kernels/kmpqs3.o" "$out/kernels/stock/libasal_kmpqs.a" \
    "-L$FLINT_PREFIX/lib" "-L$PARI_PREFIX/lib" "-L$GMP_PREFIX/lib" -lflint -lpari -lgmp -lm -o "$out/match"
