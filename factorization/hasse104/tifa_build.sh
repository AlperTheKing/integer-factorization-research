#!/bin/sh
# Usage: sh tifa_build.sh TIFA_SDIST OUT GMP_PREFIX FLINT_PREFIX MPFR_PREFIX
set -eu
if [ "$#" -ne 5 ]; then
    echo 'usage: sh tifa_build.sh TIFA_SDIST OUT GMP_PREFIX FLINT_PREFIX MPFR_PREFIX' >&2
    exit 2
fi
archive=$1
out=$2
gmp=$3
flint=$4
mpfr=$5
here=$(CDPATH='' cd "$(dirname "$0")" && pwd)
mkdir "$out"
out=$(CDPATH='' cd "$out" && pwd)
python3 - "$archive" "$out" <<'PY'
import hashlib, pathlib, sys, tarfile
archive, target = map(pathlib.Path, sys.argv[1:])
digest = hashlib.sha256(archive.read_bytes()).hexdigest()
if digest != "76da6e9cab306516ddc18ca35b97ff0d48a654ebbb2070b1b5206dd3c22112ce":
    raise ValueError("unexpected TIFA 0.5.1 source archive")
with tarfile.open(archive) as t:
    t.extractall(target, filter="data")
PY
src="$out/tifa_factor-0.5.1"
bld="$out/build"
cmake=${CMAKE:-cmake}
cc=${CLANG:-clang}
flags='-O3 -DNDEBUG -fno-vectorize -fno-slp-vectorize -U__ARM_NEON -U__SSE2__ -DTIFA_NO_SIEVE_GROUPS -DTIFA_NO_AVX512'
"$cmake" -S "$src" -B "$bld" -G 'Unix Makefiles' -DCMAKE_C_COMPILER="$cc" \
    -DCMAKE_C_FLAGS_RELEASE="$flags" -DCMAKE_BUILD_TYPE=Release -DCMAKE_EXPORT_COMPILE_COMMANDS=ON \
    -DTIFA_BUILD_TESTS=OFF -DTIFA_BUILD_BENCH=OFF -DTIFA_BUILD_PYTHON=OFF \
    -DTIFA_USE_BAKED_TUNING=OFF -DTIFA_TUNING_DIR= -DTIFA_GENERATE_DOXYGEN_DOC=OFF \
    -DGMP_INCDIR="$gmp/include" -DGMP_LIBDIR="$gmp/lib"
"$cmake" --build "$bld" --target tifa_static --parallel 1
# Check every compiled TIFA arithmetic source and the *actual* selected scan branches.
python3 - "$bld/compile_commands.json" <<'PY'
import json, pathlib, shlex, subprocess, sys
records = [r for r in json.loads(pathlib.Path(sys.argv[1]).read_text())
           if "CMakeFiles/tifa_objects.dir/" in r["command"]]
if not records:
    raise ValueError("no TIFA arithmetic objects")
for record in records:
    args = shlex.split(record["command"])
    assert {"-fno-vectorize", "-fno-slp-vectorize"} <= set(args)
    assert not {"-fvectorize", "-fslp-vectorize", "-march=native"} & set(args)
scan, = (r for r in records if r["file"].endswith("/siqs_sieve.c"))
args = shlex.split(scan["command"])
i = args.index("-o")
del args[i:i + 2]
args.remove("-c")
defines = subprocess.check_output(args + ["-dM", "-E"], cwd=scan["directory"], text=True)
for name in ["SCAN_WITH_NEON", "SCAN_WITH_SSE2", "SIEVE_WITH_GROUPS", "FILL_WITH_AVX512"]:
    if f"#define {name} 0" not in defines.splitlines():
        raise ValueError(f"{name} scalar branch not selected")
print(f"checked both vectorizer flags on {len(records)} TIFA sources; all four SIMD branches off")
PY
"$cc" $flags -std=c11 -I"$bld" -I"$src/lib/algo/include" -I"$src/lib/utils/include" \
    -I"$src/lib/data/include" -I"$flint/include" -I"$gmp/include" -I"$mpfr/include" \
    "$here/tifa_driver.c" "$bld/lib/libtifa.a" -L"$flint/lib" -lflint -L"$gmp/lib" -lgmp \
    -pthread -lm -o "$out/tifa-service"
