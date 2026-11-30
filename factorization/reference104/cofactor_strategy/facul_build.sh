#!/bin/sh
# Native single-thread benchmark backend. Requires Clang, CMake, GMP, and
# a Python interpreter with sqlite3, Flask, and Requests for upstream CMake.
set -eu
base=${1:-/private/tmp/cofactor-facul-01}
cmake=${CMAKE:-cmake}
py=${FACUL_PYTHON:-python3}
pin=692ecb7e62f0f3bdab88ee44cc60b8ded0ea1a1b
scriptdir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
mkdir -p "$base"
base=$(cd "$base" && pwd -P)
if [ ! -e "$base/upstream" ]; then
    git init -q "$base/upstream"
    git -C "$base/upstream" fetch -q --depth=1 https://github.com/cado-nfs/cado-nfs.git "$pin"
    git -C "$base/upstream" checkout -q --detach FETCH_HEAD
fi
test "$(git -C "$base/upstream" rev-parse HEAD)" = "$pin"
git -C "$base/upstream" diff --quiet HEAD
flags="-fno-vectorize -fno-slp-vectorize"
set --
if [ "$(uname -s)" != Darwin ]; then
    set -- -DCMAKE_POSITION_INDEPENDENT_CODE=ON
fi
"$cmake" -S "$base/upstream" -B "$base/build" -G "Unix Makefiles" \
    -DCMAKE_BUILD_TYPE=Release -DCMAKE_EXPORT_COMPILE_COMMANDS=ON \
    -DCMAKE_DISABLE_FIND_PACKAGE_OpenMP=TRUE -DPYTHON_EXECUTABLE="$(command -v "$py")" \
    -DCMAKE_C_FLAGS="$flags" -DCMAKE_CXX_FLAGS="$flags" "$@"
"$cmake" --build "$base/build" --target testbench -j "${BUILD_JOBS:-4}"

# Reuse the actual compile and link commands for the published testbench,
# replacing only its main translation unit and the final output type.
"$py" - "$base" "$scriptdir/facul_bridge.cpp" <<'PY'
import json
from pathlib import Path
import shlex
import subprocess
import sys

base, bridge = map(Path, sys.argv[1:])
build = base / 'build'
commands = json.loads((build / 'compile_commands.json').read_text())
entry = next(row for row in commands if row['file'].endswith('/sieve/ecm/testbench.cpp'))
compile_cmd = shlex.split(entry['command'])
original_obj = compile_cmd[compile_cmd.index('-o') + 1]
bridge_obj = str(base / 'facul_bridge.o')
compile_cmd[compile_cmd.index('-o') + 1] = bridge_obj
compile_cmd[compile_cmd.index('-c') + 1] = str(bridge)
compile_cmd.insert(1, '-fPIC')
subprocess.run(compile_cmd, cwd=entry['directory'], check=True)
link_dir = build / 'sieve/ecm'
link_file = link_dir / 'CMakeFiles/testbench.dir/link.txt'
link_cmd = shlex.split(link_file.read_text())
link_cmd[link_cmd.index(original_obj)] = bridge_obj
darwin = sys.platform == 'darwin'
library = base / ('libfaculbench.dylib' if darwin else 'libfaculbench.so')
link_cmd[link_cmd.index('-o') + 1] = str(library)
link_cmd.insert(1, '-dynamiclib' if darwin else '-shared')
subprocess.run(link_cmd, cwd=link_dir, check=True)
print(library)
PY
