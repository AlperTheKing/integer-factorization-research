#!/bin/sh
# Run here with the pinned library and YAFU prefixes from forms104/bench.md.
set -eu
if [ "$#" -lt 2 ] || [ "$#" -gt 3 ]; then echo 'usage: sh bench_build.sh FORMS_BUILD OUTPUT_DIR [main|match|crt|bsgs|ext|bsgs-ext]' >&2; exit 2; fi
: "${GMP_PREFIX:?}" "${FLINT_PREFIX:?}" "${MPFR_PREFIX:?}" "${PARI_PREFIX:?}" "${YAFU_SRC:?}"
out=$1
dest=$2
old=../batch104
variant=${3:-main}
mkdir -p "$dest"
python3 -B bench_yafu.py "$YAFU_SRC" "$dest/yafu_fermat.c"
set -- -std=gnu11 -O3 -Wall -Wextra -Werror -DBATCH104_PORTFOLIO -DBATCH104_MIX -DBATCH104_QS -DBATCH104_ECM \
    -I. "-I$FLINT_PREFIX/include" "-I$PARI_PREFIX/include" "-I$MPFR_PREFIX/include" "-I$GMP_PREFIX/include" \
    "-I$YAFU_SRC/factor/gmp-ecm" "-I$YAFU_SRC/factor/kmpqs" "-I$YAFU_SRC/arith/limb" "-I$YAFU_SRC/include" "-I$YAFU_SRC/ytools"
"${CC:-cc}" "$@" -Wno-sign-compare -c "$dest/yafu_fermat.c" -o "$dest/yafu_fermat.o"
case "$variant" in
    main) ;;
    match) set -- "$@" -DHYPER_MATCH;;
    crt) set -- "$@" -DHYPER_CRT_BENCH crt.c;;
    bsgs) set -- "$@" -DHYPER_CRT_BENCH -DHYPER_BSGS_BENCH crt.c bsgs.c;;
    bsgs-ext) set -- "$@" -DHYPER_CRT_BENCH -DHYPER_EXT_BENCH -DHYPER_BSGS_BENCH crt.c bsgs.c;;
    ext) set -- "$@" -DHYPER_CRT_BENCH -DHYPER_EXT_BENCH crt.c;;
    *) exit 2;;
esac
"${CC:-cc}" "$@" bench.c stage.c "$dest/yafu_fermat.o" "$old/back.c" "$old/batch.c" "$old/proof.c" "$old/buchstab.c" "$old/ecm.c" \
    "$old/qs_policy.c" "$out/qs.o" "$out/moment.o" "$out"/ecm/*.o "$out/kernels/kmpqs1.o" \
    "$out/kernels/kmpqs3.o" "$out/kernels/stock/libasal_kmpqs.a" \
    "-L$FLINT_PREFIX/lib" "-L$GMP_PREFIX/lib" "-L$PARI_PREFIX/lib" -lflint -lpari -lgmp -lm -o "$dest/bench"
