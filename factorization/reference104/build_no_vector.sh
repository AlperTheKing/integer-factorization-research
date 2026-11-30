#!/bin/sh
# Rebuild both measured services with the same clang vectorization settings.
set -eu
if [ "$#" -ne 6 ]; then
    echo 'usage: sh build_no_vector.sh MSIQS_SRC YAFU_SRC OUTPUT GMP_PREFIX FLINT_PREFIX MPFR_PREFIX' >&2
    exit 2
fi
msiqs=$1
yafu=$2
out=$3
gmp=$4
flint=$5
mpfr=$6
src=$(CDPATH='' cd "$(dirname "$0")" && pwd)
tiny_pin=9aae19efead320e4848464997c29c5fea3baaef4
if [ "$(git -C "$msiqs" rev-parse HEAD)" != "$tiny_pin" ] || ! git -C "$msiqs" diff --quiet "$tiny_pin"; then
    echo "expected unmodified msiqs commit $tiny_pin" >&2
    exit 1
fi
mkdir "$out"
out=$(CDPATH='' cd "$out" && pwd)
CLANG_BIN=$(command -v "${CLANG:-clang}")
CC="$out/cc"
COMPILE_LOG="$out/compiler.log"
export CLANG_BIN CC COMPILE_LOG
cat > "$CC" <<'WRAPPER'
#!/bin/sh
set -eu
printf '%s\n' "$CLANG_BIN $* -fno-vectorize -fno-slp-vectorize" >> "$COMPILE_LOG"
exec "$CLANG_BIN" "$@" -fno-vectorize -fno-slp-vectorize
WRAPPER
chmod +x "$CC"
python3 -B "$src/../lp104/multiplier_build.py" "$yafu" "$out/refs" "$gmp" "$flint" "$mpfr"
python3 -B "$src/../allrelations104/service_build.py" "$yafu" "$out/live" "$out/refs" "$gmp" "$flint" "$mpfr"
"$CC" -O3 -DNDEBUG -std=c11 -I"$msiqs/embedded" -I"$flint/include" -I"$gmp/include" \
    -I"$mpfr/include" "$src/tiny_driver.c" "$msiqs/embedded/tinysiqs128.c" \
    -L"$flint/lib" -lflint -L"$gmp/lib" -lgmp -lm -o "$out/tiny-service"
