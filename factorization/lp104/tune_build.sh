#!/bin/sh
set -eu
if [ "$#" != 1 ]; then echo 'usage: sh tune_build.sh BUILD_DIR' >&2; exit 2; fi
: "${GMP_PREFIX:?}" "${FLINT_PREFIX:?}" "${YAFU_SRC:?}"
out=$1
sh ../batch104/build_qs.sh "$YAFU_SRC" "$out/stock" "$GMP_PREFIX/include"
set -- "-I$YAFU_SRC/factor/kmpqs" "-I$GMP_PREFIX/include" "-I$FLINT_PREFIX/include"
if [ -n "${MPFR_PREFIX:-}" ]; then set -- "$@" "-I$MPFR_PREFIX/include"; fi
set -- -O3 -std=gnu11 -Wall -Wextra -Werror "$@" tune.c "$out/stock/libasal_kmpqs.a" \
    "-L$FLINT_PREFIX/lib" "-L$GMP_PREFIX/lib" -lflint -lgmp -lm
"${CC:-cc}" "$@" -o "$out/tune"
"${CC:-cc}" -DTUNE_CONFIRM "$@" -o "$out/tune-confirm"
