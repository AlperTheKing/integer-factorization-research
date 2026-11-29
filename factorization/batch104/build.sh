#!/bin/sh
# Run from this directory. Pin external libraries as documented in README.md.
set -eu
if [ "$#" != 2 ]; then
    echo 'usage: sh build.sh tree|ecm|profile|qs|mixed BUILD_DIR' >&2
    exit 2
fi
mode=$1
build=$2
: "${FLINT_PREFIX:?set FLINT_PREFIX}" "${PARI_PREFIX:?set PARI_PREFIX}" "${GMP_PREFIX:?set GMP_PREFIX}"
mkdir -p "$build"
set -- bench.c batch.c back.c proof.c "-I$FLINT_PREFIX/include" \
    "-I$PARI_PREFIX/include" "-I$GMP_PREFIX/include"
if [ -n "${MPFR_PREFIX:-}" ]; then set -- "$@" "-I$MPFR_PREFIX/include"; fi
case $mode in
    tree) ;;
    ecm|profile|qs|mixed)
        : "${YAFU_SRC:?set YAFU_SRC}"
        objects=$build/ecm-objects
        sh build_ecm.sh "$YAFU_SRC" "$objects" "$GMP_PREFIX/include"
        set -- "$@" -DBATCH104_ECM "-I$YAFU_SRC/factor/gmp-ecm" ecm.c buchstab.c \
            "$objects/tinyecm.o" "$objects/tinyecm_edw.o" "$objects/microecm_edw.o" \
            "$objects/micropm1.o" "$objects/limb2.o"
        if [ "$mode" = profile ]; then set -- "$@" -DBATCH104_PROFILE_ECM; fi
        if [ "$mode" = qs ] || [ "$mode" = mixed ]; then
            sh build_qs.sh "$YAFU_SRC" "$build/qs-objects" "$GMP_PREFIX/include"
            set -- "$@" -DBATCH104_QS "-I$YAFU_SRC/factor/kmpqs" qs.c qs_policy.c \
                "$build/qs-objects/libasal_kmpqs.a"
            if [ "$mode" = mixed ]; then set -- "$@" -DBATCH104_MIX; fi
        fi ;;
    *) echo 'expected tree, ecm, profile, qs or mixed' >&2; exit 2 ;;
esac
"${CC:-cc}" -std=c11 -O3 -Wall -Wextra -Werror "$@" "-L$FLINT_PREFIX/lib" \
    "-L$PARI_PREFIX/lib" "-L$GMP_PREFIX/lib" -lflint -lpari -lgmp -lm -o "$build/$mode"
