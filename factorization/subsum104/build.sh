#!/bin/sh
# Run in this directory with the same pinned upstream as batch104.
set -eu
if [ "$#" != 2 ]; then echo 'usage: sh build.sh bench|roots|profile|roots-probe|unrestricted BUILD_DIR' >&2; exit 2; fi
variant=$1
out=$2
: "${FLINT_PREFIX:?}" "${GMP_PREFIX:?}" "${YAFU_SRC:?}"
mkdir -p "$out"
old=../batch104
sh "$old/build_ecm.sh" "$YAFU_SRC" "$out/ecm" "$GMP_PREFIX/include"
set -- -std=gnu11 -O3 -Wall -Wextra -Werror "-I$FLINT_PREFIX/include" "-I$GMP_PREFIX/include" \
       "-I$YAFU_SRC/arith/limb" "-L$FLINT_PREFIX/lib" "-L$GMP_PREFIX/lib"
if [ -n "${MPFR_PREFIX:-}" ]; then set -- "$@" "-I$MPFR_PREFIX/include"; fi
case "$variant" in
    bench|roots)
        : "${PARI_PREFIX:?}"
        sh "$old/build_qs.sh" "$YAFU_SRC" "$out/qs" "$GMP_PREFIX/include"
        set -- "$@" -DPORTFOLIO_SUBSUM -DBATCH104_PORTFOLIO -DBATCH104_MIX -DBATCH104_QS -DBATCH104_ECM \
          "-I$PARI_PREFIX/include" "-L$PARI_PREFIX/lib" "-I$YAFU_SRC/factor/gmp-ecm" \
          "-I$YAFU_SRC/factor/kmpqs" "-I$YAFU_SRC/include" "-I$YAFU_SRC/ytools" \
          ../portfolio104/bench.c service.c "$old/back.c" "$old/batch.c" "$old/proof.c" \
          "$old/buchstab.c" "$old/ecm.c" "$old/qs.c" "$old/qs_policy.c";;
    profile) set -- "$@" profile.c;;
    roots-probe) set -- "$@" roots_probe.c all_roots.c;;
    unrestricted) set -- "$@" -DSSS_TRACE -DSSS_ROOT_TRACE unrestricted.c all_roots.c;;
    *) exit 2;;
esac
set -- "$@" search.c valuation.c base_cache.c relations.c
if [ "$variant" = roots ]; then set -- "$@" -DPORTFOLIO_ROOTS all_roots.c; fi
if [ "$variant" = bench ] || [ "$variant" = roots ]; then
    set -- "$@" "$out"/ecm/*.o "$out/qs/libasal_kmpqs.a" -lpari
else
    set -- "$@" "$out/ecm/limb2.o"
fi
"${CC:-cc}" "$@" -lflint -lgmp -lm -o "$out/$variant"
