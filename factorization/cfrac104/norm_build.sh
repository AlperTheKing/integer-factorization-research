#!/bin/sh
# Reuse the reference objects from forms104/bench_build.sh. Run here.
set -eu
if [ "$#" != 3 ]; then echo 'usage: sh norm_build.sh bench|trace|order|ordertrace FORMS_BUILD_DIR OUTPUT' >&2; exit 2; fi
variant=$1
out=$2
binary=$3
: "${GMP_PREFIX:?}" "${FLINT_PREFIX:?}" "${MPFR_PREFIX:?}" "${PARI_PREFIX:?}" "${YAFU_SRC:?}"
old=../batch104
sss=../subsum104
set -- -std=gnu11 -O3 -Wall -Wextra -Werror -I"$FLINT_PREFIX/include" -I"$GMP_PREFIX/include" \
    -I"$MPFR_PREFIX/include" -I"$PARI_PREFIX/include" -I"$YAFU_SRC/arith/limb" \
    -I"$YAFU_SRC/factor/gmp-ecm" -I"$YAFU_SRC/factor/kmpqs" -I"$YAFU_SRC/include" -I"$YAFU_SRC/ytools" \
    norm_panel.c "$sss/relations.c" "$sss/base_cache.c" "$sss/search.c" "$sss/valuation.c"
case "$variant" in
    order) set -- "$@" -DCFRAC_ORDER_PANEL; variant=bench;;
    ordertrace) set -- "$@" -DCFRAC_ORDER_PANEL; variant=trace;;
esac
case "$variant" in
    bench) set -- "$@" -DCFRAC_NORM_PANEL -DBATCH104_PORTFOLIO -DBATCH104_MIX -DBATCH104_QS -DBATCH104_ECM \
        bench.c "$old/back.c" "$old/batch.c" "$old/proof.c" "$old/buchstab.c" "$old/ecm.c" "$old/qs_policy.c" \
        "$out/qs.o" "$out/moment.o" "$out"/ecm/*.o "$out/kernels/kmpqs1.o" "$out/kernels/kmpqs3.o" \
        "$out/kernels/stock/libasal_kmpqs.a" -L"$PARI_PREFIX/lib" -lpari;;
    trace) set -- "$@" -DCFRAC_NORM_TRACE norm_trace.c "$out/ecm/limb2.o";;
    *) exit 2;;
esac
"${CC:-cc}" "$@" -L"$FLINT_PREFIX/lib" -L"$GMP_PREFIX/lib" -lflint -lgmp -lm -o "$binary"
