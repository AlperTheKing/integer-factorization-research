"""Build resident, scalar Rust wide-prefix benchmark mounts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
OUT = Path('/private/tmp/qs-wide-hybrid')
MODES = ('none', 'pm1', 'one', 'full', 'cado_fixed', 'cado')
DEFAULTS = {
    'DEFAULT_TIFA': '/private/tmp/qs-widersign-moment/balanced/retained.dylib',
    'DEFAULT_MAIN': '/private/tmp/qs-mainline-rust/quarter/retained.dylib',
    'DEFAULT_PREFIX': '/private/tmp/qs-wide-prefix/prelude.dylib',
    'DEFAULT_CADO': '/private/tmp/qs-wide-cado/prelude.dylib',
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out', type=Path, default=OUT)
    cli.add_argument('--gmp', type=Path, default=Path('/opt/homebrew/opt/gmp'))
    for key, path in DEFAULTS.items():
        cli.add_argument('--' + key.removeprefix('DEFAULT_').lower(), default=path)
    args = cli.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    defaults = {key: str(Path(getattr(args, key[8:].lower())).resolve()) for key in DEFAULTS}
    build = {}
    for mode in MODES:
        target = args.out / mode / 'retained.dylib'
        target.parent.mkdir(exist_ok=True)
        cmd = ['rustc', '--edition=2021', '--crate-type=cdylib', '-C', 'opt-level=3', '-C', 'panic=abort',
               '-C', 'target-cpu=generic', '-C', 'no-vectorize-loops', '-C', 'no-vectorize-slp',
               '-L', 'native=' + str(args.gmp / 'lib'), '-l', 'dylib=gmp',
               '-Clink-arg=-Wl,-rpath,' + str(args.gmp / 'lib')]
        if sys.platform.startswith('linux'):
            cmd += ['-l', 'dl']
        cmd += [str(HERE / 'router.rs'), '-o', str(target)]
        subprocess.run(cmd, check=True, env={**os.environ, **defaults, 'ROUTER_MODE': mode})
        build[mode] = {'command': cmd, 'sha256': sha(target)}
    pins = {'mounts': build, 'rustc': subprocess.check_output(['rustc', '-Vv'], text=True), 'defaults': defaults,
            'source_sha256': {f: sha(HERE / f) for f in ('router.rs', 'router_build.py')},
            'resolved_dependencies_at_build': {f: sha(f) for f in defaults.values() if Path(f).is_file()}}
    (args.out / 'router-build.json').write_text(json.dumps(pins, indent=2) + '\n')
    print('Built', len(build), 'providers in', args.out)


if __name__ == '__main__':
    main()
