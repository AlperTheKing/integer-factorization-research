#!/bin/sh
# Run in this directory. Required prefixes and YAFU pin are in README.md.
set -eu
if [ "$#" != 2 ]; then echo 'usage: sh build.sh bench|probe|shift|shift-probe|cm|cm-probe|isogeny|isogeny-probe BUILD_DIR' >&2; exit 2; fi
variant=$1
dir=$2
: "${FLINT_PREFIX:?}" "${PARI_PREFIX:?}" "${GMP_PREFIX:?}" "${YAFU_SRC:?}"
case $variant in
    isogeny|isogeny-probe)
        driver=bench
        set -- -DPORTFOLIO_CM -DPORTFOLIO_ISOGENY ../cm104/cm.c ../cm104/square_index.c
        if [ "$variant" = isogeny-probe ]; then driver=probe; set -- "$@" -DPORTFOLIO_PROFILE; fi ;;
    cm|cm-probe)
        driver=bench
        set -- -DPORTFOLIO_CM ../cm104/cm.c
        if [ "$variant" = cm-probe ]; then driver=probe; set -- "$@" -DPORTFOLIO_PROFILE; fi ;;
    bench) driver=bench; set -- ;;
    probe) driver=probe; set -- -DPORTFOLIO_PROFILE ;;
    shift|shift-probe)
        driver=bench
        set -- -DPORTFOLIO_SHIFT
        if [ "$variant" = shift-probe ]; then driver=probe; set -- "$@" -DPORTFOLIO_PROFILE; fi ;;
    *) exit 2 ;;
esac
old=../batch104
sh "$old/build_ecm.sh" "$YAFU_SRC" "$dir/ecm" "$GMP_PREFIX/include"
sh "$old/build_qs.sh" "$YAFU_SRC" "$dir/qs" "$GMP_PREFIX/include"
sh build_siqs.sh "$YAFU_SRC" "$dir/siqs" "$GMP_PREFIX/include"
if [ -n "${MPFR_PREFIX:-}" ]; then set -- "$@" "-I$MPFR_PREFIX/include"; fi
"${CC:-cc}" -std=gnu11 -O3 -Wall -Wextra -Werror -DBATCH104_PORTFOLIO \
  -DBATCH104_MIX -DBATCH104_QS -DBATCH104_ECM "$@" \
  "-I$FLINT_PREFIX/include" "-I$PARI_PREFIX/include" "-I$GMP_PREFIX/include" \
  "-I$YAFU_SRC/factor/gmp-ecm" "-I$YAFU_SRC/factor/kmpqs" "-I$YAFU_SRC/arith/limb" \
  "-I$YAFU_SRC/include" "-I$YAFU_SRC/ytools" "$driver.c" service.c torus.c siqs.c \
  "$old/back.c" "$old/batch.c" "$old/buchstab.c" "$old/ecm.c" "$old/proof.c" \
  "$old/qs.c" "$old/qs_policy.c" "$dir"/ecm/*.o "$dir/qs/libasal_kmpqs.a" \
  "$dir/siqs/libasal_siqs.a" "-L$FLINT_PREFIX/lib" "-L$PARI_PREFIX/lib" "-L$GMP_PREFIX/lib" \
  -lflint -lpari -lgmp -lm -o "$dir/$variant"
