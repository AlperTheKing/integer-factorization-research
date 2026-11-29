#!/bin/sh
# Run from collision104 with the same dependency prefixes as bench_build.sh.
set -eu
: "${GMP_PREFIX:?}" "${FLINT_PREFIX:?}" "${MPFR_PREFIX:?}" "${YAFU_SRC:?}" "${FORMS_BUILD:?}"
dest=${1:?usage: sh shift_native_check.sh scratch-output-directory}
mkdir -p "$dest"
for style in optimized sanitized; do
    if [ "$style" = optimized ]; then
        set -- -O3
    else
        set -- -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=all
    fi
    "${CC:-cc}" -std=gnu11 -Wall -Wextra -Werror "$@" \
        "-I$GMP_PREFIX/include" "-I$MPFR_PREFIX/include" "-I$FLINT_PREFIX/include" "-I$YAFU_SRC/arith/limb" \
        shift.c shift_native_check.c "$FORMS_BUILD/ecm/limb2.o" "-L$FLINT_PREFIX/lib" "-L$GMP_PREFIX/lib" \
        -lflint -lgmp -lm -o "$dest/shift-check-$style"
    "$dest/shift-check-$style" > "$dest/$style.txt"
done
cmp "$dest/optimized.txt" "$dest/sanitized.txt"
cat "$dest/optimized.txt"
