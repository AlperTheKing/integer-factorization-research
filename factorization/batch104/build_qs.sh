#!/bin/sh
# Build a standalone static archive of unmodified scalar YAFU KMPQS.
# Usage: sh build_qs.sh YAFU_CHECKOUT OUTPUT_DIR [GMP_INCLUDE]
set -eu
if [ "$#" -lt 2 ] || [ "$#" -gt 3 ]; then
    echo 'usage: build_qs.sh YAFU_CHECKOUT OUTPUT_DIR [GMP_INCLUDE]' >&2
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
for unit in factor/kmpqs/kmpqs factor/kmpqs/kmpqs1 factor/kmpqs/kmpqs3 \
            top/aprcl/tinyprp arith/limb/limb2 ytools/ytools; do
    "${CC:-cc}" -std=gnu11 -O3 -DNDEBUG -DKMPQS_NO_SIMD -I"$src/arith/limb" \
        -I"$src/ytools" -I"$src/include" "$@" -c "$src/$unit.c" -o "$out/${unit##*/}.o"
done
"${AR:-ar}" rcs "$out/libasal_kmpqs.a" "$out/kmpqs.o" "$out/kmpqs1.o" \
    "$out/kmpqs3.o" "$out/tinyprp.o" "$out/limb2.o" "$out/ytools.o"
