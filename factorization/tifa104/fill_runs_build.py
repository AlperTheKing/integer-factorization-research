"""Link the scalar fixed-count Rust kernel and a live coordinate-checking service."""
import argparse
from pathlib import Path
import subprocess

from build_variant import compile_objects, link, source_root
from fill_build import RUST
from reflect_build import sieve_source
from wide_build import wide_sieve

HERE = Path(__file__).resolve().parent


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ('stock', 'expanded', 'driver', 'gmp', 'flint', 'mpfr', 'out'):
        p.add_argument(arg, type=Path)
    p.add_argument('--power8', type=Path, help='also link both changes against the weighted smoothness archive')
    args = p.parse_args()
    a = args.out.resolve()
    a.mkdir()
    original = source_root(args.stock) / 'lib/utils/src/siqs_sieve.c'
    base = wide_sieve(original.read_text())
    if sieve_source(base, False) != (args.expanded / 'siqs_sieve.c').read_text():
        raise ValueError('expected the expanded package')
    source = HERE / 'fill_runs.rs'
    obj = a / 'fill_runs.o'
    subprocess.run([*RUST, '-C', 'panic=abort', '--crate-type=lib', '--emit=obj', source, '-o', obj], check=True)
    archive = args.expanded / 'libtifa-fast.a'
    checked = compile_objects(args.stock, a / 'check', {'siqs_sieve.c': sieve_source(base, True)})
    for name, objects in [('control', []), ('fixed', [obj]), ('checked', [*checked, obj])]:
        link(args.stock, a / name, args.driver, objects, args.flint, args.gmp, args.mpfr, archive)
    if args.power8:
        link(args.stock, a / 'both', args.driver, [obj], args.flint, args.gmp, args.mpfr, args.power8)


if __name__ == '__main__':
    main()
