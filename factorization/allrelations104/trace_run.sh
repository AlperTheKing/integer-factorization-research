#!/bin/sh
# Reproduce the 33-input public geometry and an exact cofactor cross-check.
set -eu
if [ "$#" -ne 3 ]; then
    echo "usage: sh trace_run.sh PINNED_YAFU WORK_DIR GMP_PREFIX" >&2
    exit 2
fi
src=$(cd "$1" && pwd)
mkdir -p "$2"
out=$(cd "$2" && pwd)
gmp=$(cd "$3" && pwd)
here=$(cd "$(dirname "$0")" && pwd)
froot=$(dirname "$here")
python3 -B "$froot/adic104/oracle_build.py" "$src" "$out/adic" "$gmp"
cc -std=gnu11 -O3 -DNDEBUG -DKMPQS_NO_SIMD -I"$froot/adic104" \
    -I"$src/factor/kmpqs" -I"$gmp/include" "$here/trace_observer.c" \
    "$out/adic/kmpqs1.o" "$out/adic/kmpqs3.o" "$out/adic/stock/libasal_kmpqs.a" \
    -L"$gmp/lib" -lgmp -lm -o "$out/observer"
head -34 "$froot/results/adic104-bench-inputs.tsv" > "$out/inputs.tsv"
"$out/adic/oracle" < "$out/inputs.tsv" > "$out/legacy.txt"
"$out/observer" < "$out/inputs.tsv" > "$out/native.txt"
python3 -B "$here/trace_export.py" "$out/native.txt" "$out/legacy.txt" "$out/inputs.tsv" \
    "$froot/results/adic104-oracle.tsv" "$out/trace_geometry.tsv" "$out/trace_checks.tsv"
cmp "$here/trace_checks.tsv" "$out/trace_checks.tsv"
