#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
: "${FLINT_PREFIX:=/tmp/asal-flint-dev/prefix}"
: "${A4_LIB:=/tmp/pairproof-a4-01}"
: "${GMP_PREFIX:=/opt/homebrew/opt/gmp}"
: "${EDWARDS_OBJECT:=/tmp/asal-word56-microecm-edw.o}"
: "${PM1_OBJECT:=/tmp/asal-word56-micropm1.o}"
: "${OUTPUT:=/tmp/orbit-incidence}"
# Embed the original reference definition verbatim, with its embedded tables resolved
# from the original source directory. No rewritten timing kernel for the control.
ref=$(mktemp -t orbit-ref)
trap 'rm -f "$ref"' EXIT
python3 - "$here/../bench/bench.rs" "$ref" <<'PY'
import sys
from pathlib import Path
source=Path(sys.argv[1]).resolve()
text=source.read_text().split('    struct Reference {',1)[1].split('    fn solve(n:',1)[0]
text='    struct Reference {'+text
text=text.replace('../../ratio_cover/oracle/',str((source.parent/'../../ratio_cover/oracle').resolve())+'/')
Path(sys.argv[2]).write_text(text)
PY
INC_REFERENCE="$ref" rustc --edition=2021 -C opt-level=3 -C target-cpu=generic -C no-vectorize-loops -C no-vectorize-slp \
  -D warnings "$here/main.rs" -L "native=$FLINT_PREFIX/lib" -L "native=$A4_LIB" \
  -L "native=$GMP_PREFIX/lib" -l gmp -C "link-arg=-Wl,-rpath,$A4_LIB" \
  -C "link-arg=$EDWARDS_OBJECT" -C "link-arg=$PM1_OBJECT" -o "$OUTPUT"
