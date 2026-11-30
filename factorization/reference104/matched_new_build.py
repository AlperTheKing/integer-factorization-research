"""Build mainline msiqs and the published native square-rulerpack engine."""

import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tifa104'))
from msiqs_build import PIN, WRAPPERS

SDIST = '7389b7a79e6ab5b3fb60410a3f476b86cd5b9e69e96dc7381037462cdbfdcf57'


def driver(name, header, wrapper, dest):
    source = (HERE.parent / 'hasse104/tifa_driver.c').read_text()
    start = source.index('    mpz_array_t *factors =')
    end = source.index('    if (!ok) {', start)
    body = source[:start] + wrapper + source[end:]
    body = body.replace('#include <tifa_factor.h>', '#include <gmp.h>\n' + header)
    body = body.replace('\\ttifa\\t', '\\t' + name + '\\t')
    path = dest / (name + '.c')
    path.write_text(body)
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('msiqs', 'sdist', 'gmp', 'flint', 'mpfr', 'output'):
        parser.add_argument(name, type=lambda s: Path(s).resolve())
    args = parser.parse_args()
    if hashlib.sha256(args.sdist.read_bytes()).hexdigest() != SDIST:
        raise ValueError('incorrect square-rulerpack-native 0.3.0 source distribution')
    rev = subprocess.check_output(['git', '-C', args.msiqs, 'rev-parse', 'HEAD'], text=True).strip()
    if rev != PIN:
        raise ValueError('incorrect msiqs revision')
    subprocess.run(['git', '-C', args.msiqs, 'diff', '--quiet', PIN], check=True)
    out = args.output
    out.mkdir()
    common = ['clang', '-O3', '-DNDEBUG', '-std=c11', '-fno-vectorize', '-fno-slp-vectorize',
              *['-I' + str(p/'include') for p in (args.flint, args.gmp, args.mpfr)]]
    libs = ['-L' + str(args.flint/'lib'), '-lflint', '-L' + str(args.gmp/'lib'), '-lgmp', '-lm']
    mainline = WRAPPERS['gmp'].replace('gmp_siqs(n, &count, 0, 0)', 'gmp_siqs(n, &count, 0, 0, 1, 0)')
    bridge = driver('mainline', '#include "siqs.h"', mainline, out)
    units = ['siqs.c', 'lanczos.c', 'pr32_iter.c', 'tinyecm64.c']
    subprocess.run([*common, '-falign-loops=32', '-I'+str(args.msiqs), bridge,
                    *[args.msiqs/u for u in units], *libs, '-o', out/'mainline'], check=True)

    with tarfile.open(args.sdist) as archive:
        archive.extractall(out, filter='data')
    engine = out/'square_rulerpack_native-0.3.0/engine'
    with (engine/'Cargo.toml').open('a') as f:
        f.write('\n[lib]\ncrate-type = ["staticlib"]\n')
    with (engine/'src/lib.rs').open('a') as f:
        f.write('\nmod bench_bridge;\n')
    shutil.copyfile(HERE/'matched_new.rs', engine/'src/bench_bridge.rs')
    env = dict(os.environ, RUSTFLAGS='-C target-cpu=generic -C no-vectorize-loops -C no-vectorize-slp')
    subprocess.run(['cargo', 'build', '--locked', '--offline', '--release', '--lib'], cwd=engine, env=env, check=True)
    header = '#include <stdint.h>\nextern int square_ruler_pair(uint64_t, uint64_t, uint64_t *, uint64_t *);'
    wrap = '''    uint64_t a = 0, b = 0;
    int ok = square_ruler_pair((uint64_t)(words >> 64), (uint64_t)words, &a, &b);
    *p = a;
    *q = b;
    ok = ok && valid_pair(words, *p, *q);
'''
    bridge = driver('ruler', header, wrap, out)
    subprocess.run([*common, bridge, engine/'target/release/libsquare_rulerpack.a',
                    *libs, '-lpthread', '-ldl', '-o', out/'ruler'], check=True)


if __name__ == '__main__':
    main()
