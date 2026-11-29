#!/bin/sh
# Build an archive of YAFU's scalar tiny SIQS, with a per-input RNG reset.
# Usage: sh build_siqs.sh YAFU_CHECKOUT OUTPUT_DIR [GMP_INCLUDE]
set -eu
if [ "$#" -lt 2 ] || [ "$#" -gt 3 ]; then
    echo 'usage: build_siqs.sh YAFU_CHECKOUT OUTPUT_DIR [GMP_INCLUDE]' >&2
    exit 2
fi
src=$1
out=$2
pin=aa04cda61605377f0bc1ea12c167d45aa9ebe0d0
if [ "$(git -C "$src" rev-parse HEAD)" != "$pin" ] || ! git -C "$src" diff --quiet "$pin"; then
    echo "expected unmodified YAFU commit $pin" >&2
    exit 1
fi
if [ "$#" -eq 3 ]; then set -- "-I$3"; else set --; fi
mkdir -p "$out"
# The two RNG variables have internal linkage. Include the original source
# in this translation unit to reset both to the pin's documented initial state.
"${CC:-cc}" -std=gnu11 -O3 -DNDEBUG -DFORCE_GENERIC -I"$src/factor/qs" \
    -I"$src/arith/limb" -I"$src/ytools" -I"$src/include" "$@" \
    -x c -c - -o "$out/cofactorize_siqs.o" <<'EOF'
#include "cofactorize_siqs.c"
void asal_siqs_reset_rng(void)
{
    rand_seed1 = 11111111;
    rand_seed2 = 22222222;
}
EOF
"${AR:-ar}" rcs "$out/libasal_siqs.a" "$out/cofactorize_siqs.o"
