#!/bin/sh
# Link the existing counter-free native objects, hiding internal symbols of each
# DSO so simultaneous candidates and the classical control do not share state.
set -eu
if [ "$#" != 5 ]; then
    echo 'usage: codex_build.sh CLASSICAL_DIR DYADIC_COUNTERFREE_DIR DYADIC_STATE_DIR STRIDE_FOLLOWUP_DIR OUT' >&2
    exit 2
fi
: "${YAFU_SRC:?}" "${GMP_PREFIX:?}"
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
base=$1
dyadic=$2
state=$3
stride=$4
out=$5
mkdir -p "$out"
case "$(uname -s)" in
    Darwin) set -- -dynamiclib -Wl,-exported_symbol,_codex_factor ;;
    Linux) set -- -shared "-Wl,--version-script=$here/codex_exports.map" ;;
    *) echo 'Unsupported dynamic-linker configuration' >&2; exit 2 ;;
esac
build() {
    file=$1
    objs=$2
    state_obj=$3
    shift 3
    "${CC:-cc}" -O3 -std=gnu11 -fPIC -Wall -Wextra -Werror \
       "-I$YAFU_SRC/factor/kmpqs" "-I$GMP_PREFIX/include" \
       "$here/codex_adapter.c" "$objs/silent_kmpqs1.o" "$objs/silent_kmpqs3.o" "$state_obj" \
       "$base/stock/libasal_kmpqs.a" "-L$GMP_PREFIX/lib" -lgmp -lm "$@" -o "$file"
}
build "$out/codex-dyadic.so" "$dyadic" "$state/native_adic.o" -DCODEX_DYADIC "$@"
build "$out/codex-even-every2.so" "$stride" "$stride/native_adic.o" "$@"
