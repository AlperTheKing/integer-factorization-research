#!/bin/sh
# Supply previous pinned classical and Edwards scalar objects, or rebuild using those experiments.
set -eu
: "${YAFU_SRC:?}" "${GMP_PREFIX:?}" "${FLINT_PREFIX:?}" "${MPFR_PREFIX:?}"
dir=$(cd "$(dirname "$0")" && pwd)
out=${1:?output directory}
refs=${2:?classical reference object directory}
ecm=${3:?upstream scalar Edwards object directory}
rev=aa04cda61605377f0bc1ea12c167d45aa9ebe0d0
test "$(git -C "$YAFU_SRC" rev-parse HEAD)" = "$rev"
git -C "$YAFU_SRC" diff --quiet "$rev"
mkdir -p "$out"
"${CC:-cc}" -O3 -std=gnu11 -DKMPQS_NO_SIMD -Wall -Wextra -Werror \
    "-I$GMP_PREFIX/include" "-I$FLINT_PREFIX/include" "-I$MPFR_PREFIX/include" \
    "-I$YAFU_SRC/arith/limb" "-I$YAFU_SRC/include" "-I$YAFU_SRC/ytools" \
    "-I$YAFU_SRC/factor/gmp-ecm" "-I$YAFU_SRC/factor/kmpqs" \
    "$dir/service.c" "$dir/service_bench.c" "$refs/kmpqs1.o" "$refs/kmpqs3.o" \
    "$refs/stock/libasal_kmpqs.a" "$ecm"/*.o "-L$GMP_PREFIX/lib" "-L$FLINT_PREFIX/lib" \
    -lflint -lgmp -lm -o "$out/bench"
"${CC:-cc}" -O3 -std=gnu11 -Wall -Wextra -Werror \
    "-I$GMP_PREFIX/include" "-I$YAFU_SRC/arith/limb" "-I$YAFU_SRC/include" "-I$YAFU_SRC/ytools" \
    "$dir/service_edges.c" "$dir/service.c" "$ecm/limb2.o" \
    "-L$GMP_PREFIX/lib" -lgmp -lm -o "$out/edges"
