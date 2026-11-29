#!/bin/sh
# Build both independently selectable exact word kernels and their differential tests.
set -eu
if [ "$#" != 1 ]; then echo 'usage: sh wordform_build.sh BUILD_DIR' >&2; exit 2; fi
: "${FLINT_PREFIX:?}" "${GMP_PREFIX:?}" "${MPFR_PREFIX:?}"
out=$1
mkdir -p "$out"
set -- -std=gnu11 -O3 -Wall -Wextra -Werror "-I$FLINT_PREFIX/include" "-I$GMP_PREFIX/include" "-I$MPFR_PREFIX/include"
cc=${CC:-cc}
"$cc" "$@" -c wordform.c -o "$out/wordform.o"
"$cc" "$@" -DWORDFORM_SHORT -Dwordform_square=short_square -Dwordform_compose=short_compose \
    -Dwordform_import=short_import -Dwordform_export=short_export -c wordform.c -o "$out/short.o"
"$cc" "$@" wordform_bench.c "$out/wordform.o" "$out/short.o" "-L$FLINT_PREFIX/lib" "-L$GMP_PREFIX/lib" -lflint -lgmp -o "$out/wordform-bench"
"$cc" "$@" wordform_check.c "$out/wordform.o" "-L$FLINT_PREFIX/lib" "-L$GMP_PREFIX/lib" -lflint -lgmp -o "$out/wordform-check"
"$cc" "$@" -DWORDFORM_SHORT wordform.c wordform_check.c "-L$FLINT_PREFIX/lib" "-L$GMP_PREFIX/lib" -lflint -lgmp -o "$out/wordform-short-check"
