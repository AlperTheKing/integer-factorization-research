"""Compile the two-generator probe with the existing scalar Montgomery arithmetic."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('out', type=Path)
    args = cli.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    ring = HERE.parent / 'rho_shape.rs'
    source = ring.read_text()
    arithmetic = source[source.index('#[derive(Clone, Copy)]'):source.index('fn walk<const')]
    incl = out / 'cross_ring.inc.rs'
    incl.write_text(arithmetic)
    lib = out / ('libcross.dylib' if sys.platform == 'darwin' else 'libcross.so')
    cmd = ['rustc', '--edition=2021', '--crate-type=cdylib', '-C', 'opt-level=3',
           '-C', 'panic=abort', '-C', 'target-cpu=generic', '-C', 'no-vectorize-loops',
           '-C', 'no-vectorize-slp', str(HERE / 'cross.rs'), '-o', str(lib)]
    subprocess.run(cmd, env={**os.environ, 'CROSS_RING':str(incl)}, check=True)
    files = [Path(__file__).resolve(), ring, incl, HERE / 'cross.rs', lib]
    record = dict(command=cmd, rustc=subprocess.check_output(['rustc', '-Vv'], text=True),
                  sha256={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
    (out / 'cross-build.json').write_text(json.dumps(record, indent=2) + '\n')
    print(lib)


if __name__ == '__main__':
    main()
