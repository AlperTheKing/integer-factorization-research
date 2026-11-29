#!/bin/sh
# Build the unmodified scalar YAFU internals used by ecm.c.
# Usage: sh build_ecm.sh YAFU_CHECKOUT OUTPUT_DIR [GMP_INCLUDE]
set -eu
if [ "$#" -lt 2 ] || [ "$#" -gt 3 ]; then
    echo 'usage: build_ecm.sh YAFU_CHECKOUT OUTPUT_DIR [GMP_INCLUDE]' >&2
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
for unit in factor/gmp-ecm/tinyecm factor/gmp-ecm/tinyecm_edw \
            factor/gmp-ecm/microecm_edw factor/gmp-ecm/micropm1 arith/limb/limb2; do
    "${CC:-cc}" -std=gnu11 -O3 -DNDEBUG -I"$src/arith/limb" -I"$src/ytools" \
        -I"$src/include" "$@" -c "$src/$unit.c" -o "$out/${unit##*/}.o"
done
