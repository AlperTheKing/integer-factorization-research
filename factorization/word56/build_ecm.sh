#!/bin/sh
# Build the three unmodified scalar YAFU dependencies into a caller's directory.
# Usage: sh build_ecm.sh /path/to/yafu /tmp/word56-yafu [GMP-include-directory]
set -eu
if [ "$#" -lt 2 ] || [ "$#" -gt 3 ]; then
    echo 'usage: build_ecm.sh YAFU_CHECKOUT OUTPUT_DIR [GMP_INCLUDE]' >&2
    exit 2
fi
src=$1
out=$2
pin=aa04cda61605377f0bc1ea12c167d45aa9ebe0d0
if [ "$(git -C "$src" rev-parse HEAD)" != "$pin" ]; then
    echo "expected YAFU commit $pin" >&2
    exit 1
fi
if [ "$#" -eq 3 ]; then set -- "-I$3"; else set --; fi
mkdir -p "$out"
for module in microecm microecm_edw micropm1; do
    "${CC:-cc}" -std=gnu11 -O3 -DNDEBUG -I"$src/arith/limb" -I"$src/ytools" \
        -I"$src/include" "$@" -c "$src/factor/gmp-ecm/$module.c" -o "$out/$module.o"
done
