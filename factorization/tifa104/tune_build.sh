#!/bin/sh
# Build the official tuner and two independent source-level checks.
set -eu
if [ "$#" -ne 5 ]; then
    echo 'usage: sh tune_build.sh STOCK_BUILD NEW_WORK GMP_PREFIX FLINT_PREFIX MPFR_PREFIX' >&2
    exit 2
fi
stock=$1
work=$2
gmp=$3
flint=$4
mpfr=$5
here=$(CDPATH='' cd "$(dirname "$0")" && pwd)
mkdir "$work"
work=$(CDPATH='' cd "$work" && pwd)
src="$stock/tifa_factor-0.5.1"
cc=${CLANG:-clang}
"${CMAKE:-cmake}" --build "$stock/build" --target tifa_tune --parallel 1
"$cc" -O2 -fno-vectorize -fno-slp-vectorize -I"$src/tools/tune" -I"$gmp/include" \
    "$here/tune_inputs.c" "$src/tools/tune/tune_numgen.c" -L"$gmp/lib" -lgmp -o "$work/inputs"
"$work/inputs" > "$work/training-inputs.tsv"
python3 -B - "$here" "$stock" "$work" "$flint" "$gmp" "$mpfr" <<'PY'
from pathlib import Path
import sys
here, stock, work, flint, gmp, mpfr = map(Path, sys.argv[1:])
sys.path.insert(0, str(here))
from build_variant import link
link(stock, work / "probe", here / "tune_probe.c", [], flint, gmp, mpfr)
PY
